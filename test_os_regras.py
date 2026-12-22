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
