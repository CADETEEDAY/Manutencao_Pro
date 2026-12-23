import json
import unittest

import backup_dados as bd


def os_exemplo(**kw):
  base = {
      "id": 7,
      "equipamento": "Ar-condicionado",
      "solicitante": "Portaria",
      "problema": "Não gela",
      "data_abertura": "01/12/2026 10:00",
      "operador": "",
      "data_finalizacao": "",
      "servico_executado": "",
      "pecas": "",
      "status": "ABERTA",
      "foto_problema": "",
  }
  base.update(kw)
  return base


class BackupDadosTest(unittest.TestCase):

  def test_exportar_nao_inclui_senha(self):
    backup = bd.montar_backup(
        [os_exemplo()],
        [],
        [{"usuario": "maria", "senha": "hash-secreto", "nome": "Maria",
          "nivel": "admin", "foto_base64": ""}],
        {"nome_empresa": "Condomínio X"},
        gerado_em="2026-12-22 14:00",
    )
    texto = bd.serializar_backup(backup)
    self.assertNotIn("hash-secreto", texto)
    self.assertNotIn('"senha"', texto)
    self.assertEqual(backup["usuarios"][0]["usuario"], "maria")

  def test_analisar_rejeita_arquivo_estranho(self):
    with self.assertRaises(bd.BackupInvalido):
      bd.analisar_backup('{"outra": "coisa"}')
    with self.assertRaises(bd.BackupInvalido):
      bd.analisar_backup("não é json")
    with self.assertRaises(bd.BackupInvalido):
      bd.analisar_backup(json.dumps(
          {"formato": bd.FORMATO, "versao": 99}))

  def test_analisar_descarta_senha_e_item_incompleto(self):
    bruto = {
        "formato": bd.FORMATO,
        "versao": 1,
        "usuarios": [
            {"usuario": "joao", "nome": "João", "senha": "abc"},
            {"usuario": "", "nome": "Sem login"},
        ],
        "ordens_servico": [os_exemplo(), {"equipamento": "Só isso"}],
    }
    backup = bd.analisar_backup(json.dumps(bruto))
    self.assertEqual(len(backup["usuarios"]), 1)
    self.assertNotIn("senha", backup["usuarios"][0])
    self.assertEqual(len(backup["ordens_servico"]), 1)

  def test_importar_mescla_sem_duplicar(self):
    existentes = {
        "ordens_servico": [os_exemplo()],
        "preventivas": [],
        "usuarios": [{"usuario": "admin", "nome": "Admin"}],
        "configuracoes": dict(bd.CONFIG_PADRAO),
    }
    backup = bd.montar_backup(
        [os_exemplo(), os_exemplo(equipamento="Elevador", problema="Parou")],
        [{"equipamento": "Gerador", "solicitante": "Síndico",
          "descricao": "Teste mensal", "periodicidade_dias": 30,
          "proxima_data": "2027-01-10", "ultima_geracao": "", "ativo": 1}],
        [{"usuario": "admin", "nome": "Outro Admin", "nivel": "admin"},
         {"usuario": "maria", "nome": "Maria", "nivel": "admin"}],
        {"nome_empresa": "Condomínio X", "contato": "tel"},
    )
    plano = bd.planejar_importacao(backup, existentes)
    c = plano["contagens"]
    self.assertEqual(c["os_importadas"], 1)
    self.assertEqual(c["os_ignoradas"], 1)
    self.assertEqual(c["preventivas_importadas"], 1)
    self.assertEqual(c["usuarios_importados"], 1)
    self.assertEqual(c["usuarios_ignorados"], 1)
    # Usuário importado nunca entra como admin.
    self.assertEqual(plano["usuarios"][0]["nivel"], "comum")
    # Configuração padrão é preenchida pelo backup.
    self.assertEqual(plano["configuracoes"]["nome_empresa"], "Condomínio X")
    self.assertEqual(plano["configuracoes"]["contato"], "tel")

  def test_importar_nao_sobrescreve_configuracao_existente(self):
    existentes = {
        "configuracoes": {
            "nome_empresa": "Empresa Atual",
            "subtitulo": "",
            "contato": "atual",
            "logo_base64": "",
        }
    }
    backup = bd.montar_backup(
        [], [], [],
        {"nome_empresa": "Empresa do Backup", "subtitulo": "Sub",
         "contato": "backup"},
    )
    plano = bd.planejar_importacao(backup, existentes)
    self.assertNotIn("nome_empresa", plano["configuracoes"])
    self.assertNotIn("contato", plano["configuracoes"])
    self.assertEqual(plano["configuracoes"]["subtitulo"], "Sub")

  def test_ida_e_volta(self):
    backup = bd.montar_backup(
        [os_exemplo()], [], [],
        {"nome_empresa": "Condomínio X"},
        gerado_em="2026-12-22 14:00",
    )
    lido = bd.analisar_backup(bd.serializar_backup(backup))
    self.assertEqual(lido["ordens_servico"][0]["equipamento"],
                     "Ar-condicionado")
    self.assertEqual(lido["configuracoes"]["nome_empresa"], "Condomínio X")


if __name__ == "__main__":
  unittest.main()


def test_historico_no_backup():
  import backup_dados as b

  os_item = {
      "id": 7, "equipamento": "Bomba", "solicitante": "Portaria",
      "problema": "Vazamento", "data_abertura": "20/12/2026 08:00",
      "status": "EM ANDAMENTO",
  }
  evento = {
      "tipo": "COMENTARIO", "autor": "Robson", "texto": "Falta a peça",
      "data_hora": "21/12/2026 09:30", "os_equipamento": "Bomba",
      "os_solicitante": "Portaria", "os_problema": "Vazamento",
      "os_data_abertura": "20/12/2026 08:00",
  }
  backup = b.montar_backup([os_item], [], [], {}, historico=[evento])
  lido = b.analisar_backup(b.serializar_backup(backup))
  assert len(lido["historico_os"]) == 1

  # OS nova no destino: comentário entra junto.
  plano = b.planejar_importacao(lido, {})
  assert plano["contagens"]["historico_importados"] == 1

  # Reimportar no mesmo lugar: duplicado ignorado.
  plano2 = b.planejar_importacao(
      lido, {"ordens_servico": [os_item], "historico_os": [evento]}
  )
  assert plano2["contagens"]["historico_importados"] == 0
  assert plano2["contagens"]["historico_ignorados"] == 1

  # Backup antigo sem a seção continua válido.
  antigo = dict(backup)
  antigo.pop("historico_os")
  assert b.analisar_backup(b.serializar_backup(antigo))["historico_os"] == []


class HistoricoBackupTest(unittest.TestCase):
  def test_historico(self):
    test_historico_no_backup()
