from pathlib import Path
import os 
from config import config 
from retriever.retriever import TextRetriever
import requests

class TerraformChatbot:
    def __init__(self):
        self.retriever = TextRetriever()
        self.model_name = config["llm"]["model"]
        self.base_url = config["llm"]["base_url"]
        self.max_tokens = config["llm"]["max_tokens"]
        self.temperature = config["llm"]["temperature"]


    def build_prompt(self, question: str, chunks: list):
        context = "\n\n".join([chunk["text"] for chunk in chunks])
        prompt = f"""You are a helpful Terraform documentation assistant.
        Use ONLY the context below to answer the question.
        If the answer is not in the context, say "I don't have enough information to answer that."

        Context:
        {context}

        Question: {question}

        Answer:"""
        return prompt


    def ask(self, question: str) -> dict:
        # Step 1 — retrieve relevant chunks
        chunks = self.retriever.retrieve(question)

        # Step 2 — build prompt with context
        prompt = self.build_prompt(question, chunks)

        # Step 3 — send to Ollama
        response = requests.post(
            self.base_url,
            json = {
                "model": self.model_name,
                "max_tokens" : self.max_tokens,
                "temperature" : self.temperature,
                "prompt": prompt,
                "stream": False
            }
        )

        # Step 4 — parse response
        response_json = response.json()
        answer = response_json["response"]  # ollama returns answer in "response" key

        # Step 5 — collect unique sources from chunks
        sources = list(set([chunk["source"] for chunk in chunks]))

        # Step 6 — return answer and sources
        return {
            "answer": answer,
            "sources": sources
        }

if __name__ == "__main__":
    chatbot = TerraformChatbot()
    question = input("Ask a Terraform question: ")
    result = chatbot.ask(question)
    
    print("\n=== ANSWER ===")
    print(result["answer"])
    
    print("\n=== SOURCES ===")
    for source in result["sources"]:
        print(f"  - {source}")



