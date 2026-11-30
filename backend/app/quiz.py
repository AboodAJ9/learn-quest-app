import json, random
from typing import Literal
from pydantic import BaseModel
from llama_index.core import PromptTemplate, VectorStoreIndex
from llama_index.core.vector_stores import MetadataFilters, ExactMatchFilter
from .llm import predict, EMBED
from .ingest import vector_store, CHUNK_DIR

class Question(BaseModel):
    question: str
    expected_answer: str
    bloom_level: Literal["erinnern", "verstehen", "anwenden"]

class Grading(BaseModel):
    verdict: Literal["richtig", "teilweise", "falsch"]
    feedback: str
    model_answer: str

Q_PROMPT = PromptTemplate(
    "Du bist Tutor:in. Erstelle GENAU EINE Prüfungsfrage auf Deutsch, die sich ausschließlich "
    "mit dem folgenden Auszug beantworten lässt. Erfinde nichts, was nicht im Auszug steht.\n"
    "Bloom-Stufe: {level}\nBereits gestellt (nicht wiederholen): {previous}\n\nAUSZUG:\n{context}")

G_PROMPT = PromptTemplate(
    "Bewerte die Antwort einer studierenden Person. Maßstab ist NUR der Kontext. "
    "Andere Formulierungen sind ok, wenn sie inhaltlich stimmen. Feedback kurz und konstruktiv.\n\n"
    "FRAGE: {question}\nERWARTET: {expected}\nANTWORT: {answer}\n\nKONTEXT:\n{context}")

def generate_question(doc_id: str, previous: list[str]):
    chunks = json.loads((CHUNK_DIR / f"{doc_id}.json").read_text())
    # Kurze Chunks (Titelfolien, Agenda) überspringen
    chunk = random.choice([c for c in chunks if len(c["text"]) > 300] or chunks)
    q = predict(Question, Q_PROMPT, context=chunk["text"],
                               level=random.choice(["erinnern", "verstehen", "anwenden"]),
                               previous="; ".join(previous) or "keine")
    return q, chunk

def grade(doc_id: str, q: Question, source_chunk: dict, answer: str):
    index = VectorStoreIndex.from_vector_store(vector_store, embed_model=EMBED)
    retriever = index.as_retriever(similarity_top_k=3, filters=MetadataFilters(
        filters=[ExactMatchFilter(key="document_id", value=doc_id)]))
    hits = retriever.retrieve(q.question)
    context = "\n---\n".join([source_chunk["text"]] + [h.node.text for h in hits])
    g = predict(Grading, G_PROMPT, question=q.question,
                               expected=q.expected_answer, answer=answer, context=context)
    sources = {(source_chunk["filename"], p) for p in source_chunk["pages"]}
    sources |= {(h.node.metadata["filename"], p) for h in hits for p in h.node.metadata["pages"]}
    return g, sorted(sources)