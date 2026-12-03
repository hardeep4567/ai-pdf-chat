
from app.core.ollama import ollama_client
from app.services.retrieval_service import retrieval_service


class ChatService:
    """Generate answers using retrieved document context."""

    async def chat(
        self,
        question: str,
        document_id: str | None = None,
    ) -> str:
        """Retrieve relevant information and generate an answer."""

        if not question.strip():
            raise ValueError("Question cannot be empty.")

        # Step 1: Retrieve relevant chunks
        context_chunks = await retrieval_service.retrieve(
            query=question,
            n_results=5,
            document_id=document_id,
        )

        if not context_chunks:
            return "No relevant information found in the document."

        # Step 2: Combine retrieved chunks
        context = "\n\n".join(context_chunks)

        # Step 3: Create system prompt
        system_prompt = """
        You are a helpful PDF assistant.

        Answer the user's question using only the provided context.

        If the answer is not available in the context,
        clearly say that the information is not available
        in the uploaded document.

        Do not make up information.
        """

        # Step 4: Create user prompt
        prompt = f"""
        Context:
        {context}

        Question:
        {question}

        Answer:
        """

        # Step 5: Generate AI response
        answer = await ollama_client.generate(
            prompt=prompt,
            system_prompt=system_prompt,
        )

        return answer


chat_service = ChatService()
