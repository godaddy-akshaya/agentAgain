from flask import Flask, render_template, request, jsonify, send_from_directory
from flask_socketio import SocketIO, emit
from werkzeug.utils import secure_filename
import os
import asyncio
import logging
import pandas as pd
from agent import ConversationalAgent

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key'  # Change this in production
app.config['UPLOAD_FOLDER'] = 'uploads'
socketio = SocketIO(app)

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Store active chat sessions
chat_sessions = {}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/static/img/<path:filename>')
def serve_static_img(filename):
    return send_from_directory('static/img', filename)

@socketio.on('connect')
def handle_connect():
    # Create a new chat session for the client
    session_id = request.sid
    chat_sessions[session_id] = ConversationalAgent()
    # Start with prompt type selection
    welcome_message = (
        "Welcome! First, I need to determine what type of analysis you need. Are you looking for:\n\n"
        "1. An initial prompt for analyzing individual customer service transcripts, or\n"
        "2. A summary of summaries prompt for analyzing multiple transcript summaries?\n\n"
        "Please respond with '1' or '2'."
    )
    emit('message', {'data': welcome_message})

@socketio.on('disconnect')
def handle_disconnect():
    # Clean up the chat session
    session_id = request.sid
    if session_id in chat_sessions:
        del chat_sessions[session_id]

@socketio.on('message')
def handle_message(message):
    session_id = request.sid
    if session_id in chat_sessions:
        agent = chat_sessions[session_id]
        try:
            # Send typing indicator
            emit('typing', {'status': True})
            
            if message.get('data') == 'clear':
                agent.clear_history()
                response = agent.chat("")  # Get initial message
            else:
                response = agent.chat(message['data'])
            
            # Small delay to ensure typing indicator is visible
            socketio.sleep(0.5)
            emit('message', {'data': response})
        except Exception as e:
            logger.error(f"Error handling message: {e}")
            emit('message', {'data': f"An error occurred: {str(e)}"})
        finally:
            # Always clear typing indicator
            emit('typing', {'status': False})

@app.route('/api/analyze', methods=['POST'])
def analyze_file():
    try:
        # Validate request
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not file.filename.endswith('.csv'):
            return jsonify({'error': 'Only CSV files are supported'}), 400

        # Get prompt from request
        prompt = request.form.get('prompt', '')
        if not prompt:
            return jsonify({'error': 'Analysis prompt is required'}), 400
        
        try:
            # Read CSV directly from the file object
            df = pd.read_csv(file)
        except pd.errors.EmptyDataError:
            return jsonify({'error': 'The CSV file is empty'}), 400
        except pd.errors.ParserError:
            return jsonify({'error': 'Invalid CSV format. Please check your file.'}), 400
        
        # Validate conversation_summary column
        if 'conversation_summary' not in df.columns:
            return jsonify({'error': f'CSV must contain "conversation_summary" column. Found columns: {", ".join(df.columns)}'}), 400
        
        # Check if conversation_summary column has data
        if df['conversation_summary'].empty or df['conversation_summary'].isna().all():
            return jsonify({'error': 'The conversation_summary column is empty'}), 400
        
        # Create a new agent and set the analysis prompt
        agent = ConversationalAgent()
        agent.analysis_prompt = prompt
        
        # Process the conversation summaries
        summaries = df['conversation_summary'].dropna().tolist()
        total_conversations = len(summaries)
        
        # Initialize analysis results
        analysis_results = {
            'total_conversations': total_conversations,
            'prompt_used': prompt,  # Include the prompt used for reference
            'summaries_analyzed': [],  # Will store individual summary analyses
            'overall_analysis': {},    # Will store aggregated insights
            'categories': {},          # Will store categorized issues
            'recommendations': []      # Will store recommendations
        }
        
        # Process each summary using the agent's prompt
        for summary in summaries:
            try:
                # Use the agent to analyze each summary based on the prompt
                analysis = agent.chat(f"Please analyze this conversation summary according to the prompt: {summary}")
                analysis_results['summaries_analyzed'].append({
                    'summary': summary,
                    'analysis': analysis
                })
                
                # Extract categories and issues
                summary_lower = summary.lower()
                
                # Categorize based on common patterns
                if 'error' in summary_lower or 'issue' in summary_lower or 'problem' in summary_lower:
                    category = 'Technical Issues'
                elif 'question' in summary_lower or 'how to' in summary_lower or 'help with' in summary_lower:
                    category = 'Support Queries'
                elif 'thank' in summary_lower or 'great' in summary_lower or 'resolved' in summary_lower:
                    category = 'Positive Feedback'
                else:
                    category = 'Other'
                
                analysis_results['categories'][category] = analysis_results['categories'].get(category, 0) + 1
                
            except Exception as e:
                logger.error(f"Error analyzing summary: {e}")
                continue
        
        # Generate overall analysis
        analysis_results['overall_analysis'] = {
            'total_conversations': total_conversations,
            'categories_distribution': {
                category: {
                    'count': count,
                    'percentage': (count / total_conversations) * 100
                }
                for category, count in analysis_results['categories'].items()
            }
        }
        
        # Generate recommendations based on the analysis
        if analysis_results['categories'].get('Technical Issues', 0) > total_conversations * 0.3:
            analysis_results['recommendations'].append("High volume of technical issues detected. Consider reviewing system stability and implementing proactive monitoring.")
        
        if analysis_results['categories'].get('Support Queries', 0) > total_conversations * 0.3:
            analysis_results['recommendations'].append("Significant number of support queries. Consider enhancing documentation and self-help resources.")
        
        return jsonify({
            'status': 'success',
            'analysis': analysis_results
        })
        
    except Exception as e:
        logger.error(f"Error analyzing file: {e}")
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    socketio.run(app, debug=True, port=5002)