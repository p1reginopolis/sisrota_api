# Sistema de Sincronização API -> Google Drive

Este sistema consome dados de uma API local, gera um relatório Excel e o envia para o Google Drive automaticamente em intervalos definidos.

## Instalação

1. Certifique-se de ter o Python instalado.
2. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```

## Configuração do Google Drive (IMPORTANTE)

Para que o sistema funcione, você precisa criar um projeto no Google Cloud e configurar as permissões corretamente.

**Passo 1: Criar Projeto e Ativar API**
1. Acesse o [Google Cloud Console](https://console.cloud.google.com/).
2. Crie um novo projeto.
3. Vá em **APIs e Serviços** > **Biblioteca**.
4. Pesquise por **Google Drive API** e clique em **ATIVAR**.

**Passo 2: Configurar Tela de Permissão OAuth (Resolvendo erro de "Acesso Bloqueado")**
1. Vá em **APIs e Serviços** > **Tela de permissão OAuth**.
2. Em "User Type", selecione **Externo** e clique em CRIAR.
3. Preencha "Nome do App" e "Email de suporte" (pode ser qualquer coisa).
4. Clique em "Salvar e Continuar" até chegar na aba **Usuários de teste** (Test Users).
5. **MUITO IMPORTANTE:** Clique em **ADD USERS** e adicione o **seu endereço de e-mail** (o mesmo que você usará para logar).
   - *Se você não fizer isso, receberá o erro "Acesso bloqueado" ou "App não verificado".*
6. Salve e volte para o painel.

**Passo 3: Criar Credenciais**
1. Vá em **APIs e Serviços** > **Credenciais**.
2. Clique em **Criar Credenciais** > **ID do cliente OAuth**.
3. Tipo de aplicativo: **App para Desktop** (ou App para Computador).
   - *Não escolha "Aplicação Web", pois dará erro.*
4. Dê um nome e clique em Criar.
5. Baixe o arquivo JSON e salve-o no seu computador.

## Como Usar

1. Execute o sistema:
   ```bash
   python main.py
   ```
2. Na interface gráfica:
   - **API URL**: Insira o endereço da API (`http://10.14.237.96:5000/sentenciados`).
   - **API Key**: Insira a chave (`59ce619c3458b4c34232cf70bc1a058d`).
   - **Credenciais**: Selecione o arquivo JSON que você baixou do Google.
   - **Intervalo**: Tempo em minutos (ex: 60).
3. Clique em **Start System**.
4. Uma janela do navegador abrirá. Faça login com o **mesmo e-mail** que você adicionou nos "Usuários de teste".
5. Se aparecer uma tela "O Google não verificou este app", clique em **Avançado** > **Acessar (Nome do App) (não seguro)**.
6. Clique em **Continuar** para autorizar.

O sistema começará a funcionar em segundo plano.
