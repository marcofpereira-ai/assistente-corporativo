"""Exceções específicas da aplicação, com mensagens acionáveis."""


class AssistenteError(Exception):
    """Erro base do projeto."""


class ConfigurationError(AssistenteError):
    """Configuração ausente, inválida ou incompatível."""


class DataQualityError(AssistenteError):
    """A base documental não passou nas validações de qualidade."""


class IndexNotReadyError(AssistenteError):
    """O índice ainda não foi criado."""


class IndexMismatchError(AssistenteError):
    """O índice foi criado com outra base, modelo ou dimensão."""


class GenerationError(AssistenteError):
    """Falha ao obter uma resposta estruturada do LLM."""
