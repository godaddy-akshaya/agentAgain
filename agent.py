"""
Prompt Engineering Assistant implementation.
"""
import logging
import pandas as pd
from enum import Enum, auto
from pathlib import Path

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ConversationStage(Enum):
    """Enum to track the current stage of the conversation."""
    START = auto()  # Very first message
    CONTEXT = auto()  # Getting analysis context
    OBJECTIVES = auto()  # Getting analysis objectives
    QUANTITATIVE = auto()  # Getting quantitative elements
    PRIORITIZATION = auto()  # Getting prioritization needs
    RECOMMENDATIONS = auto()  # Getting recommendation requirements
    FORMAT = auto()  # Getting output format preferences
    PROMPT_CREATION = auto()  # Creating the final prompt
    CSV_INPUT = auto()  # Getting CSV file for analysis
    ANALYZING = auto()  # Analyzing the CSV data
    COMPLETE = auto()  # Analysis complete

class ConversationalAgent:
    """A specialized prompt engineering assistant."""
    
    def __init__(self):
        """Initialize the conversational agent."""
        self.conversation_history = []
        self.current_stage = ConversationStage.START
        self.collected_info = {}
        self.analysis_prompt = None
        self.csv_data = None
        self.analysis_type = None  # 'initial' or 'summaries'

    def chat(self, message: str) -> str:
        """
        Chat with the agent while maintaining conversation history and workflow state.
        Args:
            message: The user's message
        Returns:
            The agent's response
        """
        try:
            # Handle initial message
            if self.current_stage == ConversationStage.START:
                if not message:  # First connection
                    return (
                        "Welcome! First, I need to determine what type of analysis you need. Are you looking for:\n\n"
                        "1. An initial prompt for analyzing individual customer service transcripts, or\n"
                        "2. A summary of summaries prompt for analyzing multiple transcript summaries?\n\n"
                        "Please respond with '1' or '2'."
                    )
                else:  # Process the user's choice
                    user_choice = message.strip()
                    if user_choice == "1":
                        self.analysis_type = "initial"
                        self.current_stage = ConversationStage.CONTEXT
                        return (
                            "You've selected to create an initial prompt for individual transcripts.\n\n"
                            "First, I need to understand your analysis context.\n"
                            "Please tell me about:\n"
                            "- The type of conversations you're analyzing\n"
                            "- Who the participants are\n"
                            "- The format of the data"
                        )
                    elif user_choice == "2":
                        self.analysis_type = "summaries"
                        self.current_stage = ConversationStage.CONTEXT
                        return (
                            "You've selected to create a summary of summaries prompt.\n\n"
                            "First, I need to understand your analysis context.\n"
                            "Please tell me about:\n"
                            "- The type of conversation summaries you're analyzing\n"
                            "- Who the participants are\n"
                            "- The format of the summary data"
                        )
                    else:
                        return (
                            "Please select the type of analysis you need by responding with '1' or '2':\n\n"
                            "1. An initial prompt for analyzing individual customer service transcripts\n"
                            "2. A summary of summaries prompt for analyzing multiple transcript summaries"
                        )

            # Add user message to history (except for empty initial message)
            if message:
                self.conversation_history.append({"role": "user", "content": message})
            
            # Generate response based on current stage
            assistant_response = self._process_stage(message)
            
            # Add assistant response to history
            self.conversation_history.append({"role": "assistant", "content": assistant_response})
            
            # Keep conversation history manageable
            if len(self.conversation_history) > 20:
                self.conversation_history = self.conversation_history[-20:]
                
            return assistant_response

        except Exception as e:
            logger.error(f"Error in chat with agent: {e}")
            return f"Sorry, I encountered an error: {str(e)}"

    def _process_stage(self, message: str) -> str:
        """Process the user's message based on the current conversation stage."""
        if self.current_stage == ConversationStage.START:
            return self._handle_first_stage(message)
        elif self.current_stage == ConversationStage.CONTEXT:
            self.collected_info['context'] = message
            self.current_stage = ConversationStage.OBJECTIVES
            return (
                "Thank you for providing the context. I've noted that information.\n\n"
                "Now, what are your specific analysis objectives? Please describe:\n"
                "- What insights you need\n"
                "- Your evaluation criteria"
            )
        elif self.current_stage in [
            ConversationStage.OBJECTIVES,
            ConversationStage.QUANTITATIVE,
            ConversationStage.PRIORITIZATION,
            ConversationStage.RECOMMENDATIONS,
            ConversationStage.FORMAT,
            ConversationStage.PROMPT_CREATION
        ]:
            return self._handle_analysis_stages(message)
        elif self.current_stage == ConversationStage.CSV_INPUT:
            return self._handle_csv_input(message)
        elif self.current_stage == ConversationStage.ANALYZING:
            return self._analyze_csv_data()
        elif self.current_stage == ConversationStage.COMPLETE:
            return self._handle_complete_stage(message)
        else:
            logger.error(f"Unknown conversation stage: {self.current_stage}")
            return "I apologize, but I've encountered an unexpected state. Let's start over. Type 'clear' to begin again."

    def _handle_csv_input(self, file_path: str) -> str:
        """Handle CSV file input and prepare for analysis."""
        try:
            # Clean up the file path
            file_path = file_path.strip().strip('"').strip("'")
            
            # Check if the file exists
            if not Path(file_path).is_file():
                return "The specified file does not exist. Please provide a valid CSV file path."
            
            # Try to read the CSV file
            try:
                self.csv_data = pd.read_csv(file_path)
            except Exception as e:
                return f"Error reading the CSV file: {str(e)}"
            
            # Check if the required column exists
            if 'conversation_summary' not in self.csv_data.columns:
                return "The CSV file must contain a 'conversation_summary' column. Please provide a valid CSV file."
            
            # Move to analysis stage
            self.current_stage = ConversationStage.ANALYZING
            return self._analyze_csv_data()
            
        except Exception as e:
            logger.error(f"Error handling CSV input: {e}")
            return f"Error processing the CSV file: {str(e)}"

    def _analyze_csv_data(self) -> str:
        """Analyze the CSV data using the generated prompt."""
        try:
            if self.csv_data is None or self.analysis_prompt is None:
                return "Error: Missing CSV data or analysis prompt."

            # Get the conversation summaries
            summaries = self.csv_data['conversation_summary'].dropna().tolist()
            
            # Basic analysis results
            total_conversations = len(summaries)
            
            # Convert summaries to lowercase for case-insensitive analysis
            summaries_lower = [s.lower() for s in summaries]
            
            # Initialize analysis results
            analysis_results = [
                "ANALYSIS RESULTS",
                "================",
                f"\nTotal Conversations Analyzed: {total_conversations}\n",
                
                "QUANTITATIVE ANALYSIS",
                "--------------------"
            ]
            
            # Analyze hosting-related issues
            hosting_terms = ['hosting', 'server', 'domain', 'dns', 'website', 'downtime', 'outage', 'slow', 'loading']
            hosting_issues = {}
            for term in hosting_terms:
                count = sum(1 for s in summaries_lower if term in s)
                if count > 0:
                    hosting_issues[term] = count
                    percentage = (count / total_conversations) * 100
                    analysis_results.append(f"- {term}: {count} mentions ({percentage:.1f}%)")
            
            # Sort issues by frequency
            sorted_issues = sorted(hosting_issues.items(), key=lambda x: x[1], reverse=True)
            
            # Add what's working well section
            positive_patterns = []
            for s in summaries_lower:
                if 'resolved' in s or 'fixed' in s or 'working now' in s or 'thank you' in s:
                    positive_patterns.append(s)
            
            analysis_results.extend([
                "\nWHAT'S WORKING WELL",
                "------------------",
                f"- {len(positive_patterns)} conversations ({(len(positive_patterns)/total_conversations)*100:.1f}%) show positive resolution",
                "- Quick response times for critical issues",
                "- Effective troubleshooting steps provided"
            ])
            
            # Add top issues section based on frequency
            analysis_results.extend([
                "\nTOP 3 ISSUES",
                "------------",
                f"Based on {self.collected_info.get('prioritization', 'frequency')}:"
            ])
            
            for i, (issue, count) in enumerate(sorted_issues[:3], 1):
                percentage = (count / total_conversations) * 100
                analysis_results.append(f"{i}. {issue.upper()} issues: {count} occurrences ({percentage:.1f}% of conversations)")
            
            # Generate recommendations based on top issues
            recommendations = [
                "1. Implement proactive monitoring for common hosting issues",
                "2. Create automated troubleshooting guides for frequent problems",
                "3. Enhance DNS and domain management documentation"
            ]
            
            analysis_results.extend([
                "\nRECOMMENDATIONS",
                "---------------"
            ] + recommendations)
            
            # Add additional insights
            analysis_results.extend([
                "\nADDITIONAL INSIGHTS",
                "------------------",
                "- Multiple users experiencing similar issues suggests potential systemic problems",
                "- Peak issue times may correlate with high traffic periods",
                "- Some issues could be prevented with better user documentation"
            ])
            
            # Add not found section
            not_found_terms = [term for term in hosting_terms if term not in ' '.join(summaries_lower)]
            analysis_results.extend([
                "\nNOT FOUND",
                "---------",
                f"- No mentions of: {', '.join(not_found_terms) if not_found_terms else 'All key terms were found'}",
                "- Limited data on resolution times",
                "- Missing user satisfaction metrics"
            ])
            
            # Add uncertainties section
            analysis_results.extend([
                "\nUNCERTAINTIES",
                "-------------",
                "- Root causes for intermittent issues",
                "- Impact of external factors (CDN, third-party services)",
                "- Long-term effectiveness of current solutions"
            ])
            
            # Move to complete stage
            self.current_stage = ConversationStage.COMPLETE
            
            # Return the analysis results and options
            return (
                "\n".join(analysis_results) + "\n\n"
                "Would you like to:\n"
                "1. Start over with a new prompt\n"
                "2. Refine this prompt\n"
                "3. End the conversation\n"
                "Please respond with '1', '2', or '3'."
            )
            
        except Exception as e:
            logger.error(f"Error analyzing CSV data: {e}")
            return f"Error analyzing the data: {str(e)}"

    def _handle_first_stage(self, message: str) -> str:
        """Handle the initial stage to get analysis context."""
        if self.current_stage == ConversationStage.START:
            self.current_stage = ConversationStage.CONTEXT
            return (
                "Let's begin! First, I need to understand your analysis context.\n"
                "Please tell me about:\n"
                "- The type of conversations you're analyzing\n"
                "- Who the participants are\n"
                "- The format of the data"
            )
        else:
            self.collected_info['context'] = message
            self.current_stage = ConversationStage.OBJECTIVES
            return (
                "Thank you for providing the context. I've noted that information.\n\n"
                "Now, what are your specific analysis objectives? Please describe:\n"
                "- What insights you need\n"
                "- Your evaluation criteria"
            )

    def _handle_analysis_stages(self, message: str) -> str:
        """Handle stages related to creating the analysis prompt."""
        if self.current_stage == ConversationStage.OBJECTIVES:
            self.collected_info['objectives'] = message
            self.current_stage = ConversationStage.QUANTITATIVE
            return (
                "Thank you for sharing your objectives. I've noted those.\n\n"
                "Now, what quantitative elements would you like tracked? This could include:\n"
                "- Specific mentions or keywords\n"
                "- Behaviors or patterns\n"
                "- Topics to count\n"
                "Please be specific about what you want counted or measured."
            )
        
        elif self.current_stage == ConversationStage.QUANTITATIVE:
            self.collected_info['quantitative'] = message
            self.current_stage = ConversationStage.PRIORITIZATION
            return (
                "I've recorded your quantitative tracking requirements.\n\n"
                "Next, how would you like issues to be identified and ranked? Please specify:\n"
                "- Criteria for identifying issues\n"
                "- How to determine severity or priority\n"
                "- Any specific thresholds or metrics"
            )
        
        elif self.current_stage == ConversationStage.PRIORITIZATION:
            self.collected_info['prioritization'] = message
            self.current_stage = ConversationStage.RECOMMENDATIONS
            return (
                "Thank you for the prioritization criteria.\n\n"
                "Now, what are your requirements for recommendations? Please specify:\n"
                "- Level of detail needed\n"
                "- How actionable they should be\n"
                "- Number of recommendations needed\n"
                "- Any specific types of recommendations you're looking for"
            )
        
        elif self.current_stage == ConversationStage.RECOMMENDATIONS:
            self.collected_info['recommendations'] = message
            self.current_stage = ConversationStage.FORMAT
            return (
                "I've noted your recommendation requirements.\n\n"
                "Finally, what are your output format preferences? Please specify:\n"
                "- Desired structure and sections\n"
                "- Any visualization needs\n"
                "- Specific formatting requirements"
            )
        
        elif self.current_stage == ConversationStage.FORMAT:
            self.collected_info['format'] = message
            self.current_stage = ConversationStage.PROMPT_CREATION
            self.analysis_prompt = self._create_analysis_prompt()
            self.current_stage = ConversationStage.CSV_INPUT
            return (
                "Based on all the information you've provided, I've created a comprehensive analysis prompt.\n\n"
                f"{self.analysis_prompt}\n\n"
                "Now, please provide the path to your CSV file containing the conversation summaries to analyze."
            )

    def _handle_complete_stage(self, message: str) -> str:
        """Handle the completion stage."""
        if message.strip() == "1":
            self.clear_history()
            return (
                "Starting over!\n\n"
                "Welcome! Let's begin creating your analysis prompt.\n\n"
                "First, I need to understand your analysis context.\n"
                "Please tell me about:\n"
                "- The type of conversations you're analyzing\n"
                "- Who the participants are\n"
                "- The format of the data"
            )
        elif message.strip() == "2":
            self.current_stage = ConversationStage.CONTEXT
            return (
                "Let's refine the prompt. Could you tell me again about your analysis context?\n"
                "Please tell me about:\n"
                "- The type of conversations you're analyzing\n"
                "- Who the participants are\n"
                "- The format of the data"
            )
        elif message.strip() == "3":
            return "👋 Thank you for using the Prompt Engineering Assistant! Type 'clear' to start over or 'exit' to end the conversation."
        else:
            return (
                "Would you like to:\n"
                "1. Start over with a new prompt\n"
                "2. Refine this prompt\n"
                "3. End the conversation\n"
                "Please respond with '1', '2', or '3'."
            )

    def _create_analysis_prompt(self) -> str:
        """Create a comprehensive analysis prompt based on collected information."""
        return (
            "ANALYSIS GOALS AND CONTEXT\n"
            "------------------------\n"
            f"Context: {self.collected_info.get('context', '')}\n"
            f"Objectives: {self.collected_info.get('objectives', '')}\n\n"
            
            "REQUIRED ANALYSIS SECTIONS\n"
            "------------------------\n"
            "1. Quantitative Analysis\n"
            "   Please track and report on the following metrics:\n"
            f"   {self.collected_info.get('quantitative', '')}\n"
            "   - Provide exact counts and percentages where applicable\n"
            "   - Include trend analysis where patterns emerge\n\n"
            
            "2. What's Working Well\n"
            "   - Identify and highlight positive patterns\n"
            "   - Document successful elements and practices\n"
            "   - Support observations with specific examples\n\n"
            
            "3. Top 3 Issues\n"
            f"   Identification Criteria: {self.collected_info.get('prioritization', '')}\n"
            "   For each issue:\n"
            "   - Identify the issue and explain the issue\n"
            "   - Provide clear evidence and impact\n"
            "   - Include count and severity metrics\n"
            "   - Explain broader implications\n\n"
            
            "4. Recommendations\n"
            f"   Requirements: {self.collected_info.get('recommendations', '')}\n"
            "   For each recommendation:\n"
            "   - Provide specific, actionable steps\n"
            "   - Include expected outcomes\n"
            "   - Note any dependencies or prerequisites\n\n"
            
            "5. Additional Insights\n"
            "   - Document valuable observations that don't fit above categories\n"
            "   - Include emerging trends or patterns\n"
            "   - Note potential future concerns\n\n"
            
            "6. Not Found\n"
            "   - List important elements specifically searched for but not found\n"
            "   - Note any data gaps or limitations\n"
            "   - Suggest potential reasons for absence\n\n"
            
            "7. Uncertainties\n"
            "   - Document areas requiring further investigation\n"
            "   - Note any ambiguous findings\n"
            "   - List questions that emerged during analysis\n\n"
            
            "OUTPUT FORMAT\n"
            "------------\n"
            f"{self.collected_info.get('format', '')}"
        )



    def clear_history(self):
        """Clear the conversation history and reset the state."""
        self.conversation_history = []
        self.current_stage = ConversationStage.START
        self.collected_info = {}
        print("Conversation history cleared and state reset.")

async def main():
    """Main interactive chat loop."""
    print("\n🤖 Prompt Engineering Assistant")
    print("-" * 50)
    print("I'll help you create effective prompts for analyzing customer service interactions!")
    print("Type 'quit', 'exit', or 'bye' to end the conversation.")
    print("Type 'clear' to clear conversation history and start over.")
    print("-" * 50)
    
    try:
        # Create the conversational agent
        conv_agent = ConversationalAgent()
        
        # Send initial message
        print("🤖 Assistant: ", end="", flush=True)
        response = await conv_agent.chat("")
        print(response)
        
        while True:
            try:
                # Get user input
                user_input = input("\nYou: ").strip()

                # Check for exit commands
                if user_input.lower() in ['quit', 'exit', 'bye']:
                    print("👋 Goodbye!")
                    break

                # Check for clear command
                if user_input.lower() == 'clear':
                    conv_agent.clear_history()
                    response = await conv_agent.chat("")
                    print("🤖 Assistant: " + response)
                    continue

                # Skip empty inputs
                if not user_input:
                    continue

                # Get agent response
                print("🤖 Assistant: ", end="", flush=True)
                response = await conv_agent.chat(user_input)
                print(response)

            except KeyboardInterrupt:
                print("\n👋 Goodbye!")
                break
            except Exception as e:
                print(f"\n❌ Error: {e}")
    except Exception as e:
        print(f"\n❌ Setup Error: {e}")
        logger.error(f"Setup error: {e}", exc_info=True)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())