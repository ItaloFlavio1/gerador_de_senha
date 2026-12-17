# IMPORTS CM — Conveniência e utilidades

Vitrine com seis utensílios de demonstração: caneca, garrafa, pote, talheres, espátula e organizador. Pedido pelo WhatsApp e cores selecionáveis. Itens com selo Exemplo devem ter preço, descrição e estoque conferidos antes da venda; remova o selo no painel ao finalizar o cadastro. Os nomes e preços iniciais são exemplos editáveis. O painel permite adicionar, editar, ocultar e excluir produtos; alterar descrições, categorias, preços, descontos, disponibilidade e opções; enviar ou remover fotos.

## Iniciar e acessar o painel

### Docker Desktop no Windows

Com Docker Desktop aberto usando o mecanismo WSL 2, copie `.env.example`
para `.env` apenas se ele ainda não existir. Preencha `SECRET_KEY` com uma
chave aleatória de pelo menos 32 caracteres e `STORE_WHATSAPP` com DDI,
DDD e número. Para acesso HTTP local, use `DOMAIN=:80` e
`SESSION_COOKIE_SECURE=false`. Se a porta 443 estiver ocupada, defina
`HTTPS_PORT=8443`; para HTTP, a porta usada é `HTTP_PORT` (padrão 80).

```powershell
docker compose up -d --build --wait
docker compose ps
```

Acesse a loja em http://127.0.0.1 e o painel em http://127.0.0.1/admin/.
Se alterar `HTTP_PORT`, inclua a nova porta no endereço. Use os acessos
existentes se o banco já foi migrado. Para criar ou redefinir um acesso:

```powershell
docker compose exec web flask --app wsgi create-admin
```

Produtos e usuários ficam no volume `imports-cm_store_data`. O banco
local em `instance` é independente após a migração; alterações feitas
no painel Docker ficam no volume. Não use `docker compose down -v`,
pois remove os dados. Para acompanhar o servidor:

```powershell
docker compose logs --tail=100 web caddy
```

### Python local

```powershell
python -m pip install -r requirements.txt
python -m flask --app run create-admin
python run.py
```

O comando `create-admin` pede usuário e senha (mínimo de 8 caracteres). Também pode ser usado para redefinir a senha de um usuário existente. As senhas são armazenadas com hash e os formulários do painel têm proteção CSRF.

- Vitrine: http://localhost:5055
- Gerenciamento: http://localhost:5055/admin/
- Produto de exemplo: http://localhost:5055/produto/caneca-ceramica

Configure o número real da loja em `app/config.py` ou antes de iniciar:

```powershell
$env:STORE_WHATSAPP="5544999999999"
```

O número fornecido no projeto é ilustrativo. Use DDI, DDD e número, apenas dígitos.

## Banco e gerenciamento

Na aba **Mensagens do WhatsApp** do painel, crie modelos com nome e texto,
visualize uma prévia e use **Salvar e aplicar** para escolher a mensagem dos
próximos pedidos. **Salvar modelo** guarda uma alternativa; editar e salvar um
modelo em uso atualiza sua mensagem. Os campos `{itens}` e `{total}` são
obrigatórios; os demais campos disponíveis aparecem no editor. Os valores
vêm do pedido validado no servidor. Modelos ficam no SQLite e acompanham o
backup. É possível voltar à mensagem original a qualquer momento.

O banco `instance/loja.sqlite3` é criado automaticamente. Produtos, categorias, opções, fotos (BLOB) e credenciais ficam no SQLite. O catálogo de `app/data/catalog.py` é importado apenas na primeira execução; editar esse arquivo depois não altera o banco. Excluir todos os produtos pelo painel mantém a vitrine vazia, mesmo ao reiniciar.

O painel permite usar preço original e preço de venda para descontos. Cada opção ocupa uma linha; um `!` antes do nome marca a opção como indisponível. Desmarcar **Exibir na vitrine** oculta o produto. Desmarcar **Disponível para pedidos** mantém a exibição e impede pedidos. Fotos aceitas: JPG, PNG e WebP, até 5 MB e 20 megapixels.

Copie a pasta `instance` com a aplicação parada para fazer backup do banco e da chave de sessão. Não publique essa pasta. Para hospedagem, defina `SECRET_KEY`, use HTTPS e servidor WSGI, configure `SESSION_COOKIE_SECURE=True` e desative o modo de desenvolvimento com `FLASK_DEBUG=0`.

O servidor consulta preços e disponibilidade no SQLite ao gerar o pedido; valores enviados pelo navegador são ignorados. O WhatsApp recebe os produtos, opções, quantidades, observações, total, pagamento e recebimento. O redirecionamento abre a mensagem pronta para o cliente enviar; não confirma pagamento nem baixa estoque automaticamente.

## Verificação

```powershell
python -m unittest discover -s tests -v
```

## Arquivos principais

- `app/database.py`: conexao, estrutura SQLite e comando create-admin.
- `app/data/catalog.py`: carga inicial e consultas do catalogo.
- `app/routes/admin_routes.py`: login, produtos e fotos.
- `app/templates/admin/`: telas do painel.
- `app/services/whatsapp_service.py`: validacao e mensagem do pedido.
- `app/config.py`: nome da loja, WhatsApp, pagamentos e entregas.
