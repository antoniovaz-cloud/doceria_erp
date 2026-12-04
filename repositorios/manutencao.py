"""SQL da rotina de manutenção do banco (tabela keepalive_log, alimentada pelo GitHub Actions)."""
import pandas as pd
from core.db import df, leitura

@leitura
def ultima_execucao():
    """Data/hora da última execução da rotina, ou None se a tabela ainda não existe ou está vazia."""
    try:
        v = df("select max(executado_em) ultimo from keepalive_log").ultimo[0]
    except Exception:
        return None
    return None if pd.isna(v) else v
