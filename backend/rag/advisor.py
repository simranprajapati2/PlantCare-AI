import os
from google import genai
from backend.rag.knowledge import retrieve_context

def answer_disease_question(plant, disease, confidence, question=None):
    context=retrieve_context(question or f"{plant} {disease} disease symptoms treatment prevention")
    grounded="\n\n".join(f"Source: {x['source']}\n{x['text']}" for x in context)
    api_key=os.getenv("GEMINI_API_KEY","").strip()
    if not api_key: raise RuntimeError("Set GEMINI_API_KEY in .env.")
    client=genai.Client(api_key=api_key)
    prompt=f"""You are PlantCare AI, an agricultural information assistant.
The ML model predicted plant: {plant}; condition: {disease}; model confidence: {confidence:.1%}.
Answer using the retrieved knowledge below. If evidence is missing, clearly say so; do not invent pesticide dosage.
Give: likely symptoms, possible causes, safe immediate steps, prevention, and when to consult a local agricultural expert.
This is informational guidance, not a laboratory diagnosis.

RETRIEVED KNOWLEDGE:
{grounded}

USER QUESTION:
{question or 'Explain this prediction and give management guidance.'}
"""
    response=client.models.generate_content(model=os.getenv("GEMINI_MODEL","gemini-2.5-flash"),contents=prompt)
    return {"answer":response.text or "No advisory generated.","sources":[x["source"] for x in context]}
