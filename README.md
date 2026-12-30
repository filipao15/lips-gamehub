# 🎮 Lip's Gamehub (Nexus Hub)

Um **launcher e hub de jogos desktop para Windows** com visual estilo console, projetado para reunir sua biblioteca de jogos (Steam, Epic Games e executáveis locais) em uma interface rápida, fluida e personalizável.

![Preview do Lip's Gamehub](screen_preview.png)

---

## ✨ Funcionalidades

- **📚 Descoberta Automática de Bibliotecas:** varredura de jogos instalados (incluindo integração com arquivos VDF da Steam e Epic Games).
- **🖼️ Gestão Automática de Capas e Assets:** scripts em Python para baixar, auditar e preencher capas e ícones faltantes.
- **⚡ Interface Fluida (240Hz):** renderização otimizada em C# com suporte a altas taxas de atualização, animações suaves e efeitos sonoros ao iniciar jogos (`launch_chime.wav`).
- **🖥️ Experiência Estilo Console:** navegação ágil com foco visual limpo, ícones personalizados e inicialização rápida via `Iniciar_Nexus_Hub.bat` / `.vbs`.

---

## 🛠️ Tecnologias Utilizadas

- **C# (.NET / Windows Desktop):** núcleo do launcher e renderização da interface (`NexusHub.cs`, `LipsGamehub.cs`, `Launcher.cs`).
- **Python:** automação de build, varredura de bibliotecas (`scan_steam.py`), auditoria de jogos (`audit_all_games.py`) e download de capas/assets (`download_all_assets.py`).
- **HTML / CSS:** recursos visuais e interface auxiliar (`app.py`, `static/`).

---

## 🚀 Como Executar

1. Clone o repositório:
   ```bash
   git clone https://github.com/filipao15/lips-gamehub.git
   cd lips-gamehub
   ```
2. Execute o launcher diretamente pelo atalho:
   - `Iniciar_Nexus_Hub.bat` (ou `Iniciar_Nexus_Hub.vbs` para abrir sem janela de console).
3. *(Opcional)* Para atualizar capas e escanear novos jogos da biblioteca:
   ```bash
   python scan_steam.py
   python download_all_assets.py
   ```
