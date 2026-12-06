"""Readers turn retrieved chunks into a structured answer {value, citations}.

- ExtractiveReader: deterministic, no language model. Reads the number in the
  top-ranked chunk and cites that chunk. Used to test the pipeline end to end.
- LLMReader: any OpenAI-compatible chat endpoint (e.g. Ollama at
  http://localhost:11434/v1). Temperature 0, JSON answer with citations.
"""
import json, re, urllib.request

NUM = re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:m2|m²|m\b|%)")


def first_number(text):
    m = NUM.search(text)
    return float(m.group(1).replace(",", ".")) if m else None


class ExtractiveReader:
    name = "extractive"

    def answer(self, question, retrieved, corpus):
        if not retrieved:
            return {"value": None, "citations": []}
        top = corpus.by_id[retrieved[0]]
        # read the value stated in the rule sentence (after the article title)
        return {"value": first_number(top["text"].split(":")[-1]) or first_number(top["text"]),
                "citations": [top["chunk_id"]]}


PROMPT = """Tu es un assistant en droit de l'urbanisme. Réponds à la question en utilisant UNIQUEMENT les extraits fournis.
Réponds uniquement par un objet JSON: {{"value": <nombre ou null>, "citations": [<identifiants des extraits utilisés>]}}.

Extraits:
{context}

Question: {question}"""


class LLMReader:
    name = "llm"

    def __init__(self, base_url, model, api_key="none", timeout=120):
        self.url = base_url.rstrip("/") + "/chat/completions"
        self.model, self.key, self.timeout = model, api_key, timeout

    def _chat(self, prompt):
        body = json.dumps({"model": self.model, "temperature": 0,
                           "messages": [{"role": "user", "content": prompt}]}).encode()
        req = urllib.request.Request(self.url, data=body, headers={
            "Content-Type": "application/json", "Authorization": f"Bearer {self.key}"})
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            return json.load(r)["choices"][0]["message"]["content"]

    def answer(self, question, retrieved, corpus):
        context = "\n".join(f"[{cid}] {corpus.by_id[cid]['text']}" for cid in retrieved) or "(aucun extrait)"
        raw = self._chat(PROMPT.format(context=context, question=question))
        m = re.search(r"\{.*\}", raw, re.S)
        try:
            out = json.loads(m.group(0)) if m else {}
        except json.JSONDecodeError:
            out = {}
        val = out.get("value")
        try:
            val = None if val is None else float(str(val).replace(",", "."))
        except ValueError:
            val = None
        cites = [c for c in out.get("citations", []) if isinstance(c, str)]
        return {"value": val, "citations": cites, "raw": raw}
