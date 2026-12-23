"""Histórico/comentários da OS: lógica pura (sem Flask/banco).

A linha do tempo junta os eventos gravados (abertura, assumida,
comentários, conclusão) e, para OS antigas sem eventos, completa com o
que já está na própria OS (data de abertura e de conclusão), sem inventar
data para o que não foi registrado.
"""
from datetime import datetime

TIPOS = ("ABERTURA", "ASSUMIDA", "COMENTARIO", "CONCLUSAO")
ROTULOS = {
    "ABERTURA": "Chamado aberto",
    "ASSUMIDA": "Assumida pelo técnico",
    "COMENTARIO": "Comentário",
    "CONCLUSAO": "Serviço concluído",
}
ICONES = {
    "ABERTURA": "assignment",
    "ASSUMIDA": "front_hand",
    "COMENTARIO": "chat_bubble",
    "CONCLUSAO": "task_alt",
}
MAX_COMENTARIO = 2000


def _dict(linha):
  if linha is None:
    return {}
  if isinstance(linha, dict):
    return dict(linha)
  try:
    return {chave: linha[chave] for chave in linha.keys()}
  except Exception:
    return {}


def normalizar_tipo(valor):
  v = str(valor or "").strip().upper()
  return v if v in TIPOS else "COMENTARIO"


def validar_comentario(texto):
  """Retorna (texto_limpo, erro). Erro vazio = pode gravar."""
  limpo = str(texto or "").strip()
  if not limpo:
    return "", "Escreva o comentário antes de enviar."
  if len(limpo) > MAX_COMENTARIO:
    return "", (
        f"O comentário passa de {MAX_COMENTARIO} caracteres."
        " Resuma um pouco e tente de novo."
    )
  return limpo, ""


def _quando(data_hora):
  texto = str(data_hora or "").strip()
  for formato in ("%d/%m/%Y %H:%M", "%d/%m/%Y", "%Y-%m-%d %H:%M",
                  "%Y-%m-%d"):
    try:
      return datetime.strptime(texto, formato)
    except ValueError:
      continue
  return None


def montar_linha_do_tempo(os_item, eventos):
  """Eventos ordenados do mais antigo para o mais novo.

  Cada item: tipo, rotulo, icone, autor, texto, data_hora.
  """
  os_dados = _dict(os_item)
  itens = []
  tipos_presentes = set()
  for ordem, evento in enumerate(eventos or []):
    e = _dict(evento)
    tipo = normalizar_tipo(e.get("tipo"))
    tipos_presentes.add(tipo)
    itens.append({
        "tipo": tipo,
        "rotulo": ROTULOS[tipo],
        "icone": ICONES[tipo],
        "autor": str(e.get("autor") or "").strip(),
        "texto": str(e.get("texto") or "").strip(),
        "data_hora": str(e.get("data_hora") or "").strip(),
        "_ordem": ordem + 10,
    })

  # OS antiga/importada sem evento de abertura: usa a data que já existe.
  if "ABERTURA" not in tipos_presentes and os_dados.get("data_abertura"):
    itens.append({
        "tipo": "ABERTURA",
        "rotulo": ROTULOS["ABERTURA"],
        "icone": ICONES["ABERTURA"],
        "autor": str(os_dados.get("solicitante") or "").strip(),
        "texto": str(os_dados.get("problema") or "").strip(),
        "data_hora": str(os_dados.get("data_abertura") or "").strip(),
        "_ordem": 0,
    })
  if (
      "CONCLUSAO" not in tipos_presentes
      and str(os_dados.get("status") or "").strip().upper() == "CONCLUÍDA"
      and os_dados.get("data_finalizacao")
  ):
    itens.append({
        "tipo": "CONCLUSAO",
        "rotulo": ROTULOS["CONCLUSAO"],
        "icone": ICONES["CONCLUSAO"],
        "autor": str(os_dados.get("operador") or "").strip(),
        "texto": str(os_dados.get("servico_executado") or "").strip(),
        "data_hora": str(os_dados.get("data_finalizacao") or "").strip(),
        "_ordem": 10_000,
    })

  def chave(item):
    quando = _quando(item["data_hora"])
    # Sem data legível vai para o fim, mantendo a ordem de gravação.
    return (quando is None, quando or datetime.max, item["_ordem"])

  itens.sort(key=chave)
  for item in itens:
    item.pop("_ordem", None)
  return itens
