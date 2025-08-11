"""
Prompt Engineering Assistant implementation.
"""
import logging
from enum import Enum, auto

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ConversationStage(Enum):
    """Enum to track the current stage of the conversation."""
    START = auto()  # Very first message
    FIRST = auto()  # Initial question about type of analysis needed
    INITIAL_PROMPT_NEEDS = auto()  # Understanding needs for initial prompt
    INITIAL_PROMPT_DESIGN = auto()  # Designing the initial prompt
    INITIAL_PROMPT_EXPLAIN = auto()  # Explaining the prompt choices
    SUMMARIES_CONTEXT = auto()  # Getting context for summaries analysis
    SUMMARIES_OBJECTIVES = auto()  # Getting analysis objectives
    SUMMARIES_QUANTITATIVE = auto()  # Getting quantitative elements
    SUMMARIES_PRIORITIZATION = auto()  # Getting prioritization needs
    SUMMARIES_RECOMMENDATIONS = auto()  # Getting recommendation requirements
    SUMMARIES_FORMAT = auto()  # Getting output format preferences
    SUMMARIES_CREATION = auto()  # Creating the final prompt
    COMPLETE = auto()  # Analysis complete

class ConversationalAgent:
    """A specialized prompt engineering assistant."""
    
    TRANSCRIPT_FRAMEWORK = """[transcript] You are tasked with analyzing and summarizing call transcripts (document above) from the customer service center of GoDaddy.com. Each conversation begins with one of the following identifiers: "System", "Bot", "Customer", "Consumer", or "Agent". "Customer" and "Consumer" are synonymous. "Agent" refers to a human support representative, while "Bot" is a chatbot. Some transcripts may contain low-quality speech-to-text conversions, so please interpret carefully and clarify where appropriate. Each turn starts with the role indicated above followed by ':', and ends with '|||'. Identifiable information like names and emails have been redacted as GD_REDACTED_NAME and GD_REDACTED_EMAIL."""

    def __init__(self):
        self.conversation_history = []
        self.current_stage = ConversationStage.START
        self.analysis_type = None
        self.collected_info = {}

    async def chat(self, message: str) -> str:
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
                self.current_stage = ConversationStage.FIRST
                return (
                    "Welcome! First, I need to determine what type of analysis you need. "
                    "Are you looking for:\n"
                    "1. An initial prompt for analyzing individual customer service transcripts, or\n"
                    "2. A summary of summaries prompt for analyzing multiple transcript summaries?\n"
                    "Please respond with '1' or '2'."
                )

            # Add user message to history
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
        if self.current_stage == ConversationStage.FIRST:
            return self._handle_first_stage(message)
        elif self.current_stage in [
            ConversationStage.INITIAL_PROMPT_NEEDS,
            ConversationStage.INITIAL_PROMPT_DESIGN,
            ConversationStage.INITIAL_PROMPT_EXPLAIN
        ]:
            return self._handle_initial_prompt_stages(message)
        elif self.current_stage in [
            ConversationStage.SUMMARIES_CONTEXT,
            ConversationStage.SUMMARIES_OBJECTIVES,
            ConversationStage.SUMMARIES_QUANTITATIVE,
            ConversationStage.SUMMARIES_PRIORITIZATION,
            ConversationStage.SUMMARIES_RECOMMENDATIONS,
            ConversationStage.SUMMARIES_FORMAT,
            ConversationStage.SUMMARIES_CREATION
        ]:
            return self._handle_summaries_stages(message)
        else:
            return self._handle_complete_stage(message)

    def _handle_first_stage(self, message: str) -> str:
        """Handle the initial stage to determine analysis type."""
        if message.strip() == "1":
            self.analysis_type = "initial"
            self.current_stage = ConversationStage.INITIAL_PROMPT_NEEDS
            return (
                "Great! Let's create an initial prompt for analyzing individual transcripts.\n"
                "First, could you tell me about your specific analysis goals and the topic "
                "(domain, emails, etc.)?"
            )
        elif message.strip() == "2":
            self.analysis_type = "summaries"
            self.current_stage = ConversationStage.SUMMARIES_CONTEXT
            return (
                "Great! Let's create a prompt for analyzing multiple transcript summaries.\n"
                "First, could you tell me about your analysis context? This includes:\n"
                "- The type of conversations you're analyzing\n"
                "- Who the participants are\n"
                "- The format of the data"
            )
        else:
            return "Please respond with '1' for initial prompt or '2' for summary of summaries."

    def _handle_initial_prompt_stages(self, message: str) -> str:
        """Handle stages related to creating an initial prompt."""
        if self.current_stage == ConversationStage.INITIAL_PROMPT_NEEDS:
            self.collected_info['goals'] = message
            self.current_stage = ConversationStage.INITIAL_PROMPT_DESIGN
            return (
                "Thank you for sharing your goals. Now, I need to know:\n"
                "1. What types of transcripts are you analyzing (phone calls, chats, emails)?\n"
                "2. What actions do you want to take based on the insights?\n"
                "3. What format would make the output most actionable for you?"
            )
        elif self.current_stage == ConversationStage.INITIAL_PROMPT_DESIGN:
            self.collected_info['details'] = message
            self.current_stage = ConversationStage.INITIAL_PROMPT_EXPLAIN
            prompt = self._create_initial_prompt()
            return (
                f"Based on your requirements, here's the proposed prompt:\n\n{prompt}\n\n"
                "Would you like me to explain the structure and reasoning behind this prompt?"
            )
        elif self.current_stage == ConversationStage.INITIAL_PROMPT_EXPLAIN:
            self.current_stage = ConversationStage.COMPLETE
            return self._explain_initial_prompt()

    def _handle_summaries_stages(self, message: str) -> str:
        """Handle stages related to creating a summaries prompt."""
        if self.current_stage == ConversationStage.SUMMARIES_CONTEXT:
            self.collected_info['context'] = message
            self.current_stage = ConversationStage.SUMMARIES_OBJECTIVES
            return "Thank you. What are your specific analysis objectives (insights needed, evaluation criteria)?"
        
        elif self.current_stage == ConversationStage.SUMMARIES_OBJECTIVES:
            self.collected_info['objectives'] = message
            self.current_stage = ConversationStage.SUMMARIES_QUANTITATIVE
            return "What quantitative elements would you like tracked (specific mentions, behaviors, topics to count)?"
        
        elif self.current_stage == ConversationStage.SUMMARIES_QUANTITATIVE:
            self.collected_info['quantitative'] = message
            self.current_stage = ConversationStage.SUMMARIES_PRIORITIZATION
            return "How would you like issues to be identified and ranked?"
        
        elif self.current_stage == ConversationStage.SUMMARIES_PRIORITIZATION:
            self.collected_info['prioritization'] = message
            self.current_stage = ConversationStage.SUMMARIES_RECOMMENDATIONS
            return "What are your requirements for recommendations (specificity, actionability, number needed)?"
        
        elif self.current_stage == ConversationStage.SUMMARIES_RECOMMENDATIONS:
            self.collected_info['recommendations'] = message
            self.current_stage = ConversationStage.SUMMARIES_FORMAT
            return "What are your output format preferences (structure, sections, visualization needs)?"
        
        elif self.current_stage == ConversationStage.SUMMARIES_FORMAT:
            self.collected_info['format'] = message
            self.current_stage = ConversationStage.SUMMARIES_CREATION
            prompt = self._create_summaries_prompt()
            self.current_stage = ConversationStage.COMPLETE
            return f"Based on your requirements, here's the proposed prompt:\n\n{prompt}"

    def _handle_complete_stage(self, message: str) -> str:
        """Handle the completion stage."""
        if message.strip() == "1":
            self.clear_history()
            return (
                "Starting over!\n\n"
                "Welcome! First, I need to determine what type of analysis you need. "
                "Are you looking for:\n"
                "1. An initial prompt for analyzing individual customer service transcripts, or\n"
                "2. A summary of summaries prompt for analyzing multiple transcript summaries?\n"
                "Please respond with '1' or '2'."
            )
        elif message.strip() == "2":
            if self.analysis_type == "initial":
                self.current_stage = ConversationStage.INITIAL_PROMPT_NEEDS
                return (
                    "Let's refine the prompt. Could you tell me again about your specific "
                    "analysis goals and the topic (domain, emails, etc.)?"
                )
            else:
                self.current_stage = ConversationStage.SUMMARIES_CONTEXT
                return (
                    "Let's refine the prompt. Could you tell me again about your analysis context? "
                    "This includes:\n"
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

    def _create_initial_prompt(self) -> str:
        """Create the initial prompt based on collected information."""
        return (
            f"{self.TRANSCRIPT_FRAMEWORK}\n\n"
            f"Analysis Goals: {self.collected_info.get('goals', '')}\n"
            f"Additional Context: {self.collected_info.get('details', '')}\n\n"
            "Please provide:\n"
            "1. Key insights and patterns\n"
            "2. Specific examples supporting the findings\n"
            "3. Actionable recommendations\n"
            "4. Areas needing attention or improvement"
        )

    def _create_summaries_prompt(self) -> str:
        """Create the summaries prompt based on collected information."""
        return (
            f"Analysis Context: {self.collected_info.get('context', '')}\n"
            f"Objectives: {self.collected_info.get('objectives', '')}\n\n"
            "Please provide:\n"
            "1. Quantitative Analysis:\n"
            f"   - Track: {self.collected_info.get('quantitative', '')}\n"
            "2. What's Working Well\n"
            "3. Top 3 Issues:\n"
            f"   - Identification criteria: {self.collected_info.get('prioritization', '')}\n"
            "4. Recommendations:\n"
            f"   - Requirements: {self.collected_info.get('recommendations', '')}\n"
            "5. Additional Insights\n"
            "6. Not Found Items\n"
            "7. Uncertainties\n\n"
            f"Output Format: {self.collected_info.get('format', '')}"
        )

    def _explain_initial_prompt(self) -> str:
        """Explain the structure and reasoning of the initial prompt."""
        return (
            "The prompt is structured in this way because:\n"
            "1. It starts with the standard transcript framework to ensure consistent interpretation\n"
            "2. It incorporates your specific goals and context to focus the analysis\n"
            "3. It requests concrete examples to support findings\n"
            "4. It emphasizes actionable insights\n\n"
            "Variations you might consider:\n"
            "- Add specific metrics to track\n"
            "- Include sentiment analysis requirements\n"
            "- Request trend identification across multiple transcripts\n\n"
            "Would you like to:\n"
            "1. Start over with a new prompt\n"
            "2. Refine this prompt\n"
            "3. End the conversation\n"
            "Please respond with '1', '2', or '3'."
        )

    def clear_history(self):
        """Clear the conversation history and reset the state."""
        self.conversation_history = []
        self.current_stage = ConversationStage.START
        self.analysis_type = None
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