import os
os.environ["TRANSFORMERS_NO_ADVISORY_WARNINGS"] = "true"
os.environ["TOKENIZERS_PARALLELISM"] = "false"

import logging
logging.getLogger("transformers").setLevel(logging.ERROR)

from functools import lru_cache

from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate


@lru_cache(maxsize=1)
def get_embeddings():
    return HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    )


def build_report_text(report_row) -> str:
    return f"""
Patient Name: {report_row['patient_name']}
DOB: {report_row['dob'] or 'Not set'}
Gender: {report_row['gender'] or 'Not set'}
Contact Info: {report_row['contact_info'] or 'Not set'}

Provider: {report_row['provider_name'] or 'Not set'}
Specialization: {report_row['specialization'] or 'Not set'}

Encounter Date: {report_row['encounter_date'] or 'Not set'}
Encounter Reason: {report_row['reason'] or 'Not set'}

Clinical Summary:
{report_row['summary_text'] or 'No summary available.'}

Transcript:
{report_row['transcript'] or 'No transcript available.'}
""".strip()


def generate_report_rag_response(user_question: str, report_row, google_api_key: str) -> str:
    if not google_api_key:
        return "Gemini API key is missing. Please enter it in the sidebar."

    report_text = build_report_text(report_row)

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=80
    )

    docs = [Document(page_content=report_text)]
    chunks = splitter.split_documents(docs)

    vector_store = FAISS.from_documents(
        chunks,
        get_embeddings()
    )

    retriever = vector_store.as_retriever(search_kwargs={"k": 3})
    relevant_docs = retriever.invoke(user_question)

    context = "\n\n".join(doc.page_content for doc in relevant_docs)

    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        google_api_key=google_api_key
    )

    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "You are a helpful clinical report assistant. "
            "Answer only from the provided patient report context. "
            "Do not diagnose. Do not provide emergency medical advice. "
            "Use simple language. If the answer is not found in the report, say that."
        ),
        (
            "user",
            "Question: {question}\n\nReport Context:\n{context}"
        )
    ])

    chain = prompt | llm

    response = chain.invoke({
        "question": user_question,
        "context": context
    })

    return response.content