# Para onde foram as seis linhas?

Uma importação pode criar três produtos e, mesmo assim, ter processado as seis linhas. O relatório JSON explica a decisão por registro e permite repetir o lote sem duplicar itens.

| Execução do exemplo | Incluídos | Atualizados | Iguais | Rejeitados |
| --- | ---: | ---: | ---: | ---: |
| Primeira | 3 | 1 | 1 | 1 |
| Segunda | 0 | 0 | 5 | 1 |

## Experimente

Use Python 3.11+ na raiz do projeto. O modo de demonstração usa SQLite em memória, com dois produtos fictícios já cadastrados. A última linha de [catalogo.csv](catalogo.csv) não tem código.

```bash
python importar.py --previa
python importar.py --repetir
python -m unittest -v
```

Para usar uma base local persistente, execute `python importar.py catalogo.csv --banco teste.db`. Uma base nova começa vazia, sem os dois itens da demonstração. Acrescente `--previa` para avaliar o lote sem gravar alterações nos dados.

## Contrato de importação

- Entrada UTF-8 com cabeçalho `codigo,nome,quantidade`. Espaços nas bordas são removidos e o código passa para maiúsculas. Os identificadores `007` e `7` permanecem distintos.
- O primeiro registro válido de cada código prevalece. Repetições dentro do lote ficam no relatório de rejeições.
- Linhas inválidas não impedem o processamento das válidas. Um erro estrutural de leitura, como aspas sem fechamento, desfaz a transação do lote.
- A numeração inclui o cabeçalho e conta registros CSV. Um campo entre aspas pode ocupar várias linhas físicas.

O exemplo mantém o relatório em memória. Em cargas extensas, prefira processar lotes limitados e persistir o relatório por etapas.
