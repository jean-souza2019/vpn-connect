# VPN Connect

Gerenciador de VPN GlobalProtect para Linux Mint 22.3 XFCE, com ícone persistente no painel via Ayatana AppIndicator.

## Funcionamento

O aplicativo inicia `gp-saml-gui -g GATEWAY -P` em um processo separado. `-g` autentica diretamente no gateway e `-P` usa PolicyKit para elevar somente o OpenConnect. Senhas, tokens e cookies não são armazenados pelo aplicativo. Logs exibidos na interface são sanitizados.

O gateway fica em `~/.config/vpn-connect/settings.ini`, com permissão 0600. A aplicação roda como usuário normal e gerencia apenas o processo que iniciou.

## Instalação

O instalador verifica as dependências, mas não instala pacotes automaticamente. Instale os pacotes do sistema antes de executar `install.sh`.

### Ubuntu 22.04 ou 24.04

O pacote `gp-saml-gui` fica no repositório `universe`. Habilite-o e instale as dependências:

```bash
sudo add-apt-repository universe
sudo apt update
sudo apt install \
  python3 \
  python3-gi \
  gir1.2-ayatanaappindicator3-0.1 \
  gir1.2-notify-0.7 \
  openconnect \
  gp-saml-gui \
  policykit-1 \
  libnotify-bin \
  iproute2 \
  procps \
  sudo
```

No Ubuntu padrão, com GNOME, instale também o suporte ao indicador da bandeja:

```bash
sudo apt install gnome-shell-extension-appindicator
```

### Linux Mint 22.x XFCE

Atualize os índices e instale as dependências:

```bash
sudo apt update
sudo apt install \
  python3 \
  python3-gi \
  gir1.2-ayatanaappindicator3-0.1 \
  gir1.2-notify-0.7 \
  openconnect \
  gp-saml-gui \
  policykit-1 \
  libnotify-bin \
  iproute2 \
  procps \
  sudo
```

### Executar o instalador

Depois de instalar as dependências, entre na pasta do projeto e execute:

```bash
cd /caminho/para/vpn-connect
chmod +x install.sh
./install.sh
```

Para iniciar automaticamente com a sessão gráfica:

```bash
./install.sh --autostart
```

Para permitir que o botão de conexão use o OpenConnect sem solicitar a senha administrativa toda vez:

```bash
./install.sh --polkit-no-password
```

As opções podem ser combinadas:

```bash
./install.sh --autostart --polkit-no-password
```

Essa opção deve ser executada como usuário normal, não como `root`. Ela solicita `sudo` uma vez durante a instalação e cria uma regra PolicyKit restrita ao usuário atual e aos executáveis necessários. Ela não concede acesso geral a `sudo`.

Após a instalação, abra `VPN Connect` pelo menu de aplicativos, informe o gateway GlobalProtect e clique em `Conectar`.

### Configuração e desinstalação

As configurações ficam em `~/.config/vpn-connect/settings.ini`, com permissão `0600`. Para remover o aplicativo:

```bash
./uninstall.sh
```

A desinstalação remove os lançadores e, quando instalada, a regra PolicyKit. As configurações do usuário são preservadas.

## Testes

```bash
python3 -m unittest discover -s tests -v
```

O teste de conexão deve ser feito manualmente em uma sessão XFCE, após configurar o gateway. Nenhum teste inicia ou interrompe VPN automaticamente.

## Arquitetura

`settings.py` cuida apenas de preferências não secretas; `vpn.py` executa o fluxo assíncrono, controla o processo e modela o estado; `tray.py` contém a janela GTK, o menu do indicador, notificações e atualização de ícones. A interface permanece responsiva durante SAML/MFA porque a leitura do processo ocorre em uma thread.

