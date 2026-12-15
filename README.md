# Backup e Integridade

Laboratório de continuidade operacional que leva um volume demonstrativo e um dump de banco até uma restauração verificada.

<p><img src="assets/linux.svg" width="23" height="23" alt="linux"> <img src="assets/python.svg" width="23" height="23" alt="python"> <img src="assets/sqlite.svg" width="23" height="23" alt="sqlite"></p>

## Contexto e problema

A recuperação depende de arquivos íntegros, consistência do banco e instruções que outra pessoa consiga seguir.

## Objetivos

Exercitar coleta, validação, retenção e comprovação de recuperação usando um serviço fictício em diretórios locais.

## Participação profissional

Implementei e documentei rotinas de backup, verificação de integridade e recuperação de serviços. O portfólio registra também preparação de cópias externas e apoio à operação.

## Tecnologias na experiência profissional

Linux, Bash, Python, Docker, SFTP somente leitura, MariaDB e SHA-256.

## Tecnologias na demonstração

Python, SQLite, ZIP, SHA-256 e agendamento opcional por systemd ou cron.

## Arquitetura conceitual

```mermaid
flowchart LR
    Volume --> Coleta
    SQLite --> Dump
    Coleta --> Snapshot
    Dump --> Snapshot
    Snapshot --> Verificacao[Hash e restauração isolada]
    Verificacao --> Repositorio[Arquivo final e registro]
```

## Decisões técnicas

A API de backup do SQLite lê uma visão consistente do banco antes de gerar o dump. A restauração ocorre em área temporária. O ZIP final só é publicado após conferir o manifesto e abrir o banco recuperado. A política imprime os excedentes de retenção para revisão do operador.

## Funcionamento

A rotina copia o volume, produz um dump SQL, verifica o snapshot, restaura em outro diretório e executa a verificação do SQLite. A saída JSON contém o arquivo, o horário e os nomes fora da retenção.

## Desafios técnicos

Dimensionar o tempo de recuperação, detectar alterações durante a cópia e separar o teste de restauração da origem.

## Competências aplicadas

Automação, consistência do banco, design de recuperação, integridade e tratamento de falhas.

## Funcionalidades

Inventário fictício, snapshot de volume, dump SQLite, manifesto SHA-256, recuperação isolada, estado de execução em JSON e retenção informativa.

## Instalação e execução

Use Python 3.12 em Linux.

```sh
python3 operacao.py demo ./origem-demo
python3 operacao.py executar ./origem-demo ./snapshots-demo --manter 3
```

Para agendamento, chame o segundo comando com caminhos absolutos em um timer ou no cron e registre o stdout. A operação `restaurar` do utilitário básico recebe um ZIP e um diretório novo.

## Testes

A suíte `python3 -m unittest -v` cobre integridade, recuperação, recusa de links, colisão, retenção e interrupção quando o dump falha.

## Limitações

O exemplo usa volume e banco locais, com limite de 32 MiB por snapshot. Transferência remota, exclusão automática de excedentes, retenção legal e recuperação de bancos produtivos ficam fora do escopo.

## Possíveis evoluções

Demonstrar um destino SFTP descartável e uma política de retenção validada por inventário.

Ícones de tecnologias do Devicon 2.18.0. [Licença dos ícones](assets/LICENSE-DEVICON.txt)
