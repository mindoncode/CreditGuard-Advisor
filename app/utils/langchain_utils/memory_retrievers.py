from langchain.memory import (
    ConversationBufferMemory,
    ConversationBufferWindowMemory,
)



class MemoryRetriever:
    def __init__(self) -> None:
        pass

    def retrieve_conversation_memory(
        self, 
        memory_key: str = "chat_history", 
        return_messages: bool = True
    ):
        return ConversationBufferMemory(
            memory_key=memory_key, return_messages=return_messages
        )
    
    def retrieve_conversation_window_memory(
        self,
        memory_key: str = "chat_history", 
        return_messages: bool = True,
        window_size: int = 5,
        ):
        return ConversationBufferWindowMemory(
            memory_key=memory_key,
            return_messages=return_messages,
            k=window_size
        )




        








