# Backup e integridade | laboratório

Criação de snapshot ZIP local, verificação SHA-256 e restauração em diretório novo. Use Python 3.12 em Linux e uma pasta temporária. Arquivos especiais e links não fazem parte do snapshot. O limite de dados de cada snapshot é 32 MiB.

```sh
lab=$(mktemp -d)
mkdir "$lab/origem"
printf '%s\n' 'conteúdo sintético' > "$lab/origem/exemplo.txt"
python3 backup_lab.py criar "$lab/origem" "$lab/copia.zip"
python3 backup_lab.py restaurar "$lab/copia.zip" "$lab/recuperado"
python3 -m unittest -v
```

O manifesto detecta mudanças no conteúdo. A autenticidade depende de guardar a cópia e seu hash em local confiável. Faça snapshots de origem estável. Programação e retenção externas devem criar nomes únicos e verificar cada recuperação antes de remover cópias antigas. O exemplo não configura timers nem serviços automaticamente.
