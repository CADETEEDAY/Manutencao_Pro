from datetime import date

import os_regras as r


def test_prioridade():
  assert r.normalizar_prioridade("alta") == "ALTA"
  assert r.normalizar_prioridade("urgente") == "URGENTE"
  assert r.normalizar_prioridade("") == "NORMAL"
  assert r.normalizar_prioridade("qualquer") == "NORMAL"


def test_prazo():
  assert r.normalizar_prazo("2026-12-25") == "2026-12-25"
  assert r.normalizar_prazo("25/12/2026") == ""
  assert r.normalizar_prazo("2026-13-40") == ""
  assert r.prazo_formatado("2026-12-25") == "25/12/2026"
  assert r.prazo_formatado("") == ""


def test_vencida():
  hoje = date(2026, 12, 22)
  assert r.os_vencida("2026-12-21", "ABERTA", hoje)
  assert r.os_vencida("2026-12-21", "EM ANDAMENTO", hoje)
  assert not r.os_vencida("2026-12-22", "ABERTA", hoje)
  assert not r.os_vencida("2026-12-21", "CONCLUÍDA", hoje)
  assert not r.os_vencida("", "ABERTA", hoje)


def test_senha():
  assert r.precisa_trocar_senha("12345")
  assert r.precisa_trocar_senha("outra", flag_trocar_senha=1)
  assert not r.precisa_trocar_senha("outra-senha")
  assert r.senha_nova_valida("abc", "abc")
  assert r.senha_nova_valida("12345", "12345")
  assert r.senha_nova_valida("segredo1", "segredo2")
  assert r.senha_nova_valida("segredo1", "segredo1") == ""


ORDENS = [
    {"id": 1, "equipamento": "Bomba d'água", "solicitante": "Portaria",
     "operador": "", "problema": "Vazamento", "status": "ABERTA",
     "prioridade": "URGENTE", "prazo": "2026-12-20"},
    {"id": 2, "equipamento": "Elevador 01", "solicitante": "Gerência",
     "operador": "Robson", "problema": "Ruído", "status": "EM ANDAMENTO",
     "prioridade": "ALTA", "prazo": "2026-12-30"},
    {"id": 3, "equipamento": "Portão", "solicitante": "Apto 302",
     "operador": "Robson", "problema": "Travado", "status": "CONCLUÍDA",
     "prioridade": "NORMAL", "prazo": "2026-12-10"},
    {"id": 4, "equipamento": "Iluminação", "solicitante": "Portaria",
     "operador": "Maria", "problema": "Lâmpada", "status": "ABERTA",
     "prioridade": "BAIXA", "prazo": ""},
]


def _ids(lista):
  return [o["id"] for o in lista]


def test_filtro_status():
  assert _ids(r.filtrar_ordens(ORDENS, status="abertas")) == [1, 2, 4]
  assert _ids(r.filtrar_ordens(ORDENS, status="aberta")) == [1, 4]
  assert _ids(r.filtrar_ordens(ORDENS, status="em_andamento")) == [2]
  assert _ids(r.filtrar_ordens(ORDENS, status="concluida")) == [3]
  assert _ids(r.filtrar_ordens(ORDENS, status="qualquer")) == [1, 2, 3, 4]


def test_filtro_prioridade_tecnico_vencidas():
  hoje = date(2026, 12, 23)
  assert _ids(r.filtrar_ordens(ORDENS, prioridade="urgente")) == [1]
  assert _ids(r.filtrar_ordens(ORDENS, operador="robson")) == [2, 3]
  assert _ids(r.filtrar_ordens(ORDENS, operador=r.SEM_TECNICO)) == [1]
  assert _ids(r.filtrar_ordens(
      ORDENS, somente_vencidas=True, hoje=hoje)) == [1]
  assert r.tecnicos_das_ordens(ORDENS) == ["Maria", "Robson"]


def test_busca_texto_sem_acento():
  assert _ids(r.filtrar_ordens(ORDENS, texto="bomba")) == [1]
  assert _ids(r.filtrar_ordens(ORDENS, texto="gerencia")) == [2]
  assert _ids(r.filtrar_ordens(ORDENS, texto="concluida")) == [3]
  assert _ids(r.filtrar_ordens(
      ORDENS, texto="portaria", status="abertas")) == [1, 4]


import unittest


class OsRegrasTest(unittest.TestCase):
  def test_tudo(self):
    test_prioridade()
    test_prazo()
    test_vencida()
    test_senha()
    test_filtro_status()
    test_filtro_prioridade_tecnico_vencidas()
    test_busca_texto_sem_acento()
