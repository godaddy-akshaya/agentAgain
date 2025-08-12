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
async def analyze_file():
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if not file.filename.endswith('.csv'):
        return jsonify({'error': 'Only CSV files are supported'}), 400
    
    try:
        # Save the file
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # Create a new agent and analyze the file
        agent = ConversationalAgent()
        df = pd.read_csv(filepath)
        
        if 'conversation_summary' not in df.columns:
            os.remove(filepath)
            return jsonify({'error': 'CSV file must contain a conversation_summary column'}), 400
        
        # Analyze the data using the agent
        analysis = await agent.analyze_file(filepath)
        
        # Clean up
        os.remove(filepath)
        
        return jsonify({'analysis': analysis})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    socketio.run(app, debug=True, port=5002)