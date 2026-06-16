"""LLM arka uclari: anthropic (varsayilan) | openai | openrouter | ollama.
Hepsi tek bir call_json(prompt) arayuzu sunar ve dict dondurur."""
import re
import json
from . import config


def _extract_json(text):
    if not text:
        return {}
    try:
        return json.loads(text)
    except Exception:
        pass
    # ```json ... ``` blogu
    m = re.search(r"```(?:json)?\s*(\{.*\}|\[.*\])\s*```", text, re.DOTALL)
    if m:
        try:
            return json.loads(m.group(1))
        except Exception:
            pass
    # ilk { ... } veya [ ... ]
    m = re.search(r"(\{.*\}|\[.*\])", text, re.DOTALL)
    if m:
        try:
            return json.loads(m.group(1))
        except Exception:
            return {}
    return {}


def _anthropic(prompt, temperature):
    if not config.ANTHROPIC_API_KEY:
        raise RuntimeError(".env icinde ANTHROPIC_API_KEY tanimli degil. .env.example'i kopyalayip anahtarinizi girin.")
    import anthropic
    client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
    msg = client.messages.create(
        model=config.ANTHROPIC_MODEL,
        max_tokens=8000,
        temperature=temperature,
        messages=[{"role": "user", "content": prompt}],
    )
    parts = [b.text for b in msg.content if getattr(b, "type", "") == "text"]
    return _extract_json("\n".join(parts))


def _openai_like(prompt, temperature, api_key, base_url, model, json_mode=True):
    from openai import OpenAI
    client = OpenAI(api_key=api_key, base_url=base_url)
    kw = {}
    if json_mode:
        kw["response_format"] = {"type": "json_object"}
    try:
        r = client.chat.completions.create(
            model=model, temperature=temperature,
            messages=[{"role": "user", "content": prompt}], **kw)
    except Exception:
        r = client.chat.completions.create(
            model=model, temperature=temperature,
            messages=[{"role": "user", "content": prompt}])
    return _extract_json(r.choices[0].message.content)


def _ollama(prompt, temperature):
    from ollama import Client
    c = Client(host=config.OLLAMA_HOST)
    try:
        r = c.chat(model=config.OLLAMA_MODEL,
                   messages=[{"role": "user", "content": prompt}],
                   format="json",
                   options={"num_ctx": 32768, "temperature": temperature})
    except Exception:
        r = c.chat(model=config.OLLAMA_MODEL,
                   messages=[{"role": "user", "content": prompt}],
                   options={"num_ctx": 32768, "temperature": temperature})
    return _extract_json(r["message"]["content"])


def call_json(prompt, temperature=None):
    """Secili saglayiciya gore LLM cagrisi yapar, dict dondurur.
    Hangi saglayicinin kullanilacagi config.PROVIDER (= .env'deki LLM_PROVIDER) ile belirlenir.
    Yeni saglayici eklemek: yukariya bir _yeni(prompt, t) fonksiyonu yaz, asagiya 'if p == ...' ekle."""
    t = config.TEMPERATURE if temperature is None else temperature
    p = config.PROVIDER
    if p == "anthropic":
        return _anthropic(prompt, t)
    if p == "openai":
        return _openai_like(prompt, t, config.OPENAI_API_KEY,
                            config.OPENAI_BASE_URL, config.OPENAI_MODEL)
    if p == "openrouter":
        return _openai_like(prompt, t, config.OPENROUTER_API_KEY,
                            "https://openrouter.ai/api/v1", config.OPENROUTER_MODEL,
                            json_mode=False)
    if p == "ollama":
        return _ollama(prompt, t)
    raise ValueError("Bilinmeyen LLM_PROVIDER: %s" % p)


def selftest():
    """API baglantisini tek kucuk cagriyla dogrular. Tam taramadan once kullanin."""
    print("Saglayici:", config.PROVIDER)
    try:
        r = call_json('Sadece su JSON\'i don: {"ok": true}')
        if r.get("ok") is True or "ok" in r:
            print("BAGLANTI OK ✔  (model yanit verdi:", r, ")")
            return True
        print("Yanit alindi ama beklenen formatta degil:", r)
        return False
    except Exception as e:
        print("BAGLANTI HATASI:", e)
        return False
