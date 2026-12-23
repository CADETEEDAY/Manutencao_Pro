"""Backup portátil do Manutenção Pro (exportar/importar).

Formato JSON versionado, sem senhas: o campo ``senha`` dos usuários nunca
entra no arquivo. A importação mescla com o que já existe — nada é apagado
e registros duplicados (mesma chave natural) são ignorados.

Este módulo é lógica pura (sem Flask/banco) para poder ser testado sozinho.
"""

import json

FORMATO = "manutencao-pro-backup"
VERSAO = 1

MAX_ITENS_POR_SECAO = 10000
MAX_TEXTO = 20000
MAX_FOTO = 12_000_000  # foto/logo em base64

CAMPOS_OS = (
    "equipamento",
    "solicitante",
    "problema",
    "data_abertura",
    "operador",
    "data_finalizacao",
    "servico_executado",
    "pecas",
    "status",
    "foto_problema",
)
CAMPOS_PREVENTIVA = (
    "equipamento",
    "solicitante",
    "descricao",
    "periodicidade_dias",
    "proxima_data",
    "ultima_geracao",
    "ativo",
)
# Sem "senha" de propósito: senha não vai no backup.
CAMPOS_USUARIO = ("usuario", "nome", "nivel", "foto_base64")
CAMPOS_CONFIG = ("nome_empresa", "subtitulo", "contato", "logo_base64")
# Histórico/comentários: a OS é identificada pela chave natural (sem o id,
# que muda de aparelho), para o comentário voltar para o chamado certo.
CAMPOS_HISTORICO = (
    "tipo",
    "autor",
    "texto",
    "data_hora",
    "os_equipamento",
    "os_solicitante",
    "os_problema",
    "os_data_abertura",
)

# Valores de fábrica da configuração: tratados como "vazio" na importação,
# para o backup conseguir restaurar a identidade numa instalação nova.
CONFIG_PADRAO = {
    "nome_empresa": "Manutenção Predial",
    "subtitulo": "Gestão Operacional de Serviços",
    "contato": "",
    "logo_base64": "",
}


class BackupInvalido(ValueError):
  pass


def _texto(valor, limite=MAX_TEXTO):
  if valor is None:
    return ""
  texto = str(valor)
  return texto[:limite]


def _linha_para_dict(linha):
  if linha is None:
    return {}
  if isinstance(linha, dict):
    return dict(linha)
  try:
    return {chave: linha[chave] for chave in linha.keys()}
  except Exception:
    return {}


def _filtrar(linha, campos):
  dados = _linha_para_dict(linha)
  resultado = {}
  for campo in campos:
    limite = MAX_FOTO if "foto" in campo or "logo" in campo else MAX_TEXTO
    valor = dados.get(campo)
    if campo in ("periodicidade_dias", "ativo"):
      try:
        resultado[campo] = int(valor)
      except (TypeError, ValueError):
        resultado[campo] = 30 if campo == "periodicidade_dias" else 1
    else:
      resultado[campo] = _texto(valor, limite)
  if dados.get("id") is not None:
    resultado["origem_id"] = dados["id"]
  return resultado


def montar_backup(ordens, preventivas, usuarios, configuracoes,
                  gerado_em="", historico=None):
  """Monta o dicionário do backup a partir das linhas do banco."""
  return {
      "formato": FORMATO,
      "versao": VERSAO,
      "gerado_em": _texto(gerado_em, 64),
      "aviso": (
          "Este arquivo não contém senhas. Guarde-o em local seguro: ele"
          " tem ordens de serviço, preventivas, usuários e configurações"
          " da empresa."
      ),
      "ordens_servico": [_filtrar(o, CAMPOS_OS) for o in (ordens or [])],
      "preventivas": [
          _filtrar(p, CAMPOS_PREVENTIVA) for p in (preventivas or [])
      ],
      "usuarios": [_filtrar(u, CAMPOS_USUARIO) for u in (usuarios or [])],
      "configuracoes": _filtrar(configuracoes, CAMPOS_CONFIG),
      "historico_os": [
          _filtrar(h, CAMPOS_HISTORICO) for h in (historico or [])
      ],
  }


def serializar_backup(backup):
  return json.dumps(backup, ensure_ascii=False, indent=2)


def _validar_secao(dados, nome, campos, obrigatorios):
  secao = dados.get(nome, [])
  if secao is None:
    return []
  if not isinstance(secao, list):
    raise BackupInvalido(f"A seção '{nome}' do backup está inválida.")
  if len(secao) > MAX_ITENS_POR_SECAO:
    raise BackupInvalido(f"A seção '{nome}' do backup é grande demais.")
  itens = []
  for item in secao:
    if not isinstance(item, dict):
      continue
    limpo = _filtrar(item, campos)
    if any(not str(limpo.get(campo, "")).strip() for campo in obrigatorios):
      continue
    itens.append(limpo)
  return itens


def analisar_backup(texto):
  """Valida e limpa o conteúdo de um arquivo de backup.

  Levanta BackupInvalido com mensagem amigável se não for um backup nosso.
  Qualquer campo de senha presente no arquivo é descartado aqui.
  """
  if isinstance(texto, (bytes, bytearray)):
    try:
      texto = texto.decode("utf-8")
    except UnicodeDecodeError:
      raise BackupInvalido("O arquivo não é um backup válido (codificação).")
  try:
    dados = json.loads(texto)
  except (TypeError, ValueError):
    raise BackupInvalido("O arquivo não é um backup válido (JSON).")
  if not isinstance(dados, dict) or dados.get("formato") != FORMATO:
    raise BackupInvalido(
        "Este arquivo não é um backup do Manutenção Pro."
    )
  try:
    versao = int(dados.get("versao", 0))
  except (TypeError, ValueError):
    versao = 0
  if versao < 1 or versao > VERSAO:
    raise BackupInvalido(
        "Versão de backup não suportada por esta versão do aplicativo."
    )
  config = dados.get("configuracoes") or {}
  if not isinstance(config, dict):
    raise BackupInvalido("A seção 'configuracoes' do backup está inválida.")
  return {
      "formato": FORMATO,
      "versao": versao,
      "gerado_em": _texto(dados.get("gerado_em"), 64),
      "ordens_servico": _validar_secao(
          dados, "ordens_servico", CAMPOS_OS,
          ("equipamento", "solicitante", "problema", "data_abertura"),
      ),
      "preventivas": _validar_secao(
          dados, "preventivas", CAMPOS_PREVENTIVA,
          ("equipamento", "solicitante", "descricao", "proxima_data"),
      ),
      "usuarios": _validar_secao(
          dados, "usuarios", CAMPOS_USUARIO, ("usuario", "nome")
      ),
      "configuracoes": _filtrar(config, CAMPOS_CONFIG),
      # Backup antigo não tem a seção: entra como lista vazia.
      "historico_os": _validar_secao(
          dados, "historico_os", CAMPOS_HISTORICO,
          ("tipo", "data_hora", "os_equipamento", "os_data_abertura"),
      ),
  }


def _chave_os(item):
  return tuple(
      str(item.get(campo, "")).strip().lower()
      for campo in (
          "equipamento",
          "solicitante",
          "problema",
          "data_abertura",
          "status",
      )
  )


def _chave_preventiva(item):
  return tuple(
      str(item.get(campo, "")).strip().lower()
      for campo in (
          "equipamento",
          "solicitante",
          "descricao",
          "periodicidade_dias",
          "proxima_data",
      )
  )


def planejar_importacao(backup, existentes):
  """Decide o que importar mesclando, sem apagar nada do existente.

  ``existentes``: dict com listas de linhas atuais (dicts) nas chaves
  ordens_servico/preventivas/usuarios e a configuração atual.
  Retorna o que inserir, o que aplicar na configuração e as contagens.
  """
  existentes = existentes or {}

  os_existentes = {
      _chave_os(_filtrar(o, CAMPOS_OS))
      for o in existentes.get("ordens_servico") or []
  }
  novas_os = []
  os_ignoradas = 0
  for item in backup.get("ordens_servico") or []:
    chave = _chave_os(item)
    if chave in os_existentes:
      os_ignoradas += 1
      continue
    os_existentes.add(chave)
    novas_os.append({c: item.get(c, "") for c in CAMPOS_OS})

  prev_existentes = {
      _chave_preventiva(_filtrar(p, CAMPOS_PREVENTIVA))
      for p in existentes.get("preventivas") or []
  }
  novas_prev = []
  prev_ignoradas = 0
  for item in backup.get("preventivas") or []:
    chave = _chave_preventiva(item)
    if chave in prev_existentes:
      prev_ignoradas += 1
      continue
    prev_existentes.add(chave)
    novas_prev.append({c: item.get(c) for c in CAMPOS_PREVENTIVA})

  logins_existentes = {
      str(_linha_para_dict(u).get("usuario", "")).strip().lower()
      for u in existentes.get("usuarios") or []
  }
  novos_usuarios = []
  usuarios_ignorados = 0
  for item in backup.get("usuarios") or []:
    login = str(item.get("usuario", "")).strip().lower()
    if not login or login in logins_existentes:
      usuarios_ignorados += 1
      continue
    logins_existentes.add(login)
    novos_usuarios.append(
        {
            "usuario": login,
            "nome": item.get("nome", ""),
            # Nunca importar privilégio: usuário importado entra comum e o
            # administrador define uma senha nova para ele no app.
            "nivel": "comum",
            "foto_base64": item.get("foto_base64", ""),
        }
    )

  def _chave_os_sem_status(item):
    dados = _linha_para_dict(item)
    return tuple(
        str(dados.get(campo, "")).strip().lower()
        for campo in (
            "equipamento", "solicitante", "problema", "data_abertura",
        )
    )

  def _chave_evento(item):
    dados = _linha_para_dict(item)
    return (
        _chave_os_sem_status({
            "equipamento": dados.get("os_equipamento", ""),
            "solicitante": dados.get("os_solicitante", ""),
            "problema": dados.get("os_problema", ""),
            "data_abertura": dados.get("os_data_abertura", ""),
        })
        + tuple(
            str(dados.get(campo, "")).strip().lower()
            for campo in ("tipo", "autor", "texto", "data_hora")
        )
    )

  os_disponiveis = {
      _chave_os_sem_status(o)
      for o in existentes.get("ordens_servico") or []
  } | {_chave_os_sem_status(o) for o in novas_os}
  eventos_existentes = {
      _chave_evento(_filtrar(h, CAMPOS_HISTORICO))
      for h in existentes.get("historico_os") or []
  }
  novo_historico = []
  historico_ignorados = 0
  for item in backup.get("historico_os") or []:
    chave = _chave_evento(item)
    if chave[0:4] not in os_disponiveis or chave in eventos_existentes:
      historico_ignorados += 1
      continue
    eventos_existentes.add(chave)
    novo_historico.append({c: item.get(c, "") for c in CAMPOS_HISTORICO})

  config_atual = _filtrar(existentes.get("configuracoes"), CAMPOS_CONFIG)
  config_backup = backup.get("configuracoes") or {}
  config_aplicar = {}
  for campo in CAMPOS_CONFIG:
    valor_backup = str(config_backup.get(campo, "") or "")
    valor_atual = str(config_atual.get(campo, "") or "")
    if valor_backup and (
        not valor_atual or valor_atual == CONFIG_PADRAO.get(campo)
    ):
      config_aplicar[campo] = valor_backup

  return {
      "ordens_servico": novas_os,
      "preventivas": novas_prev,
      "usuarios": novos_usuarios,
      "configuracoes": config_aplicar,
      "historico_os": novo_historico,
      "contagens": {
          "os_importadas": len(novas_os),
          "os_ignoradas": os_ignoradas,
          "preventivas_importadas": len(novas_prev),
          "preventivas_ignoradas": prev_ignoradas,
          "usuarios_importados": len(novos_usuarios),
          "usuarios_ignorados": usuarios_ignorados,
          "config_campos_aplicados": len(config_aplicar),
          "historico_importados": len(novo_historico),
          "historico_ignorados": historico_ignorados,
      },
  }
