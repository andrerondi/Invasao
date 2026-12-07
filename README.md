<div align="center">

# 🚀 Invasão Alien — Edição Arcade Profissional

**De um protótipo de estudos de 2022 a um *space shooter* arcade completo em Python & Pygame-CE.**

![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Pygame-CE](https://img.shields.io/badge/Pygame--CE-2.5%2B-4AF594?style=for-the-badge)
![Tests](https://img.shields.io/badge/Pytest-35%20passing-00D4FF?style=for-the-badge&logo=pytest&logoColor=white)
![Audio](https://img.shields.io/badge/Audio-100%25%20Procedural-F45CB8?style=for-the-badge)

<br />

![Comparativo Antes vs Depois](screenshots/07_antes_vs_depois_social.png)

### 🎬 [Assista ao Vídeo de Demonstração (1280×720 · com Áudio Chiptune)](screenshots/invasao_demo.mp4)

> 📌 *A versão original de 2022 foi preservada integralmente na história do Git e marcada na tag [`v1.0-original`](../../tree/v1.0-original).*

</div>

---

## ✨ A Evolução do Projeto

O **Invasão Alien** nasceu em 2022 como um projeto simples de aprendizado em Python. Ele foi completamente reestruturado para uma arquitetura modular de jogos profissionais — separando simulação, renderização, áudio procedural, efeitos visuais e persistência, com suíte completa de testes automatizados.

| Aspecto | Versão Original (`v1.0-original`) | Edição Profissional (`v3.0`) |
| :--- | :--- | :--- |
| **Loop & Física** | Dependente de FPS, com `sleep()` bloqueante | **60 FPS com Delta Time (`dt`)** e zero travamentos |
| **Resolução & Cenários** | Fixa em `1750×800`, fundo cinza único | **`1280×720` escalonável**, **4 Biomas/Setores** + Tela Cheia (`F11`) + CRT (`C`) |
| **Áudio** | Silencioso | **3 trilhas chiptune + 16 SFX** sintetizados em PCM 16-bit |
| **Naves & Modos** | 1 nave, 1 modo | **3 Naves** + **3 Dificuldades** + **Co-op 2P** + **Boss Rush** |
| **Inimigos & Chefes** | 1 alien estático | **6 classes** (incl. **Escudeiro**) + **Asteroides** + **3 Chefes Únicos** |
| **Habilidades** | Tiro simples | **Dash (`Shift`)**, **EMP (`E`)**, **Overdrive**, **Drones** e **Upgrades Roguelite** |
| **Metagame** | Sem persistência | **Hangar Permanente (Cristais)**, **Top 5** e **10 Conquistas** |
| **Qualidade** | Funções acopladas, sem testes | Arquitetura desacoplada + **35 testes no `pytest`** |

---

## 📸 Galeria de Telas

<table>
  <tr>
    <td align="center" width="50%">
      <img src="screenshots/02_depois_menu.png" alt="Menu Principal" />
      <br /><sub><b>Menu Principal</b> — Seleção de Nave, Dificuldade e Top 3</sub>
    </td>
    <td align="center" width="50%">
      <img src="screenshots/03_depois_gameplay.png" alt="Gameplay em Ação" />
      <br /><sub><b>Combate a 60 FPS</b> — Drones, ÓVNI, Power-ups, Barreiras e Combo</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="screenshots/04_depois_boss_emp.png" alt="Batalha contra Boss" />
      <br /><sub><b>Nave-Mãe (Boss) + Pulso EMP</b> — Barra de vida e onda de choque</sub>
    </td>
    <td align="center" width="50%">
      <img src="screenshots/05_depois_upgrades.png" alt="Upgrades Roguelite" />
      <br /><sub><b>Upgrades Roguelite</b> — Escolha 1 entre 3 melhorias por ciclo</sub>
    </td>
  </tr>
  <tr>
    <td align="center" colspan="2">
      <img src="screenshots/06_depois_guia_conquistas.png" alt="Guia de Combate e Conquistas" width="72%" />
      <br /><sub><b>Guia de Combate & Conquistas</b> — Bestiário, Power-ups, 7 Conquistas e Top 5</sub>
    </td>
  </tr>
</table>

---

## 🎮 Principais Mecânicas

- **🛸 3 Naves & Co-op Local (1P / 2P)**:
  - **Interceptador**: máxima agilidade e cadência de disparo.
  - **Vanguard**: equilíbrio tático, já inicia com Escudo de Energia.
  - **Titã**: blindagem pesada (`+1 Vida` inicial).
  - **Modo 2P Co-op (`F2` ou botão `X` no controle)**: jogue em dupla com 2 controles Xbox ou teclado + controle!
- **⚡ Habilidades Táticas**:
  - **Dash (`Shift`)**: esquiva instantânea com invulnerabilidade curta.
  - **Bomba EMP (`E` / `B`)**: carrega ao abater inimigos e neutraliza todos os projéteis inimigos da tela.
- **🌌 4 Biomas Dinâmicos & Variações de Fase**: Órbita Terrestre, Cinturão de Asteroides, Nebulosa Carmesim e Cidadela Cibernética — alternando entre grade tática, **Esquadrão em V**, **Campo de Meteoros** e escolta com **Escudeiro**.
- **👹 3 Chefes Únicos + Modo Boss Rush (`B`)**: enfrente a **Nave-Mãe** (Onda 5), os **Gêmeos Cibernéticos** (Onda 10) e o **Dreadnought Colossal** com Mega-Laser telegrafado (Onda 15).
- **💎 Cristais & Hangar Permanente (`H`)**: colete cristais e compre upgrades permanentes (Blindagem Extra, Capacitor EMP, Núcleo de Armas, Propulsor Tático e Atrator Quântico).
- **🔥 Overdrive**: mantenha uma sequência em `COMBO x5` para ativar disparos turbinados e `+50%` pontos.
- **🃏 Upgrades Roguelite**: a cada 3 ondas e após derrotar cada Boss, escolha uma melhoria permanente para a partida (**Gatilho Turbo**, **Drone Aliado**, **Escudo Regenerativo**, **Munição Perfurante**, **Propulsores Mk.II**, **Núcleo EMP + Vida**).
- **💊 7 Cápsulas de Power-up**: Tiro Duplo (`2X`), Tiro Triplo (`3X`), Tiro Rápido (`RF`), Escudo (`SH`), Laser Perfurante (`LZ`), Ímã de Cápsulas (`MG`) e Vida Extra (`+1`).
- **🎵 Áudio 100% Procedural**: sintetizador em memória gerando 3 músicas chiptune (*Menu*, *Combate* e *Boss*) com redução automática na Pausa e controles independentes (`M` som geral / `N` música).

---

## 🕹️ Controles

| Ação | Teclado (1P) | Teclado Co-op (P1 / P2) | Controle Xbox / SDL2 |
| :--- | :--- | :--- | :--- |
| **Mover nave** | `←` / `→` ou `A` / `D` | `A`/`D` (P1) · `←`/`→` ou `J`/`L` (P2) | Analógico Esq. ou D-Pad |
| **Atirar** | `Espaço` / `↑` / `W` | `W`/`Espaço` (P1) · `↑`/`I` (P2) | Botão `A` ou Gatilho `RT` |
| **Dash tático** | `Shift` | `Shift Esq.` (P1) · `Shift Dir.` (P2) | Botão `B` |
| **Bomba EMP** | `E` ou `B` | `E` (P1) · `O` (P2) | Botão `X` |
| **Pausar / Retomar** | `P` ou `Esc` | `P` ou `Esc` | `Start` |
| **Áudio / Música** | `M` *(tudo)* · `N` *(música)* | `M` / `N` | — |
| **Visual** | `C` *(CRT)* · `F11` *(Tela Cheia)* | `C` / `F11` | — |
| **Menu Inicial** | `Tab` *(Nave)* · `D` *(Dificuldade)* · `F2` *(1P/2P)* · `B` *(Boss Rush)* · `H` *(Hangar)* · `G` *(Guia)* | `Tab`/`D`/`F2`/`B`/`H`/`G` | `LB`/`RB` Nave · `Y` Dif. · `X` 1P/2P · `Back` Modo · `B` Hangar · `A` Jogar |

---

## ⚡ Como Executar

### Pré-requisitos
- Python **3.9+**

### Instalação e Execução

```bash
git clone https://github.com/andrerondi/Invasao.git
cd Invasao

python3 -m venv .venv
source .venv/bin/activate   # No Windows: .venv\Scripts\activate
pip install pygame-ce pytest

# Iniciar o jogo
python main.py
```
*(Também funciona executando `python alien_invasion.py` para compatibilidade com a versão original.)*

### Rodar os Testes Automatizados

```bash
pytest
```

---

## 🧱 Arquitetura do Projeto

```text
Invasao/
├── main.py                     # Ponto de entrada principal
├── alien_invasion.py           # Wrapper compatível com a versão v1
├── pyproject.toml              # Configuração de pacote e pytest
├── screenshots/                # Prints comparativos e vídeo demo (.mp4)
├── src/invasao/
│   ├── app.py                  # Loop 60 FPS, eventos, janela e gamepad
│   ├── core/
│   │   ├── settings.py         # Estados, dificuldades, naves e balanceamento
│   │   ├── audio.py            # Sintetizador PCM 16-bit (3 músicas + 16 SFX)
│   │   ├── gamepad.py          # Suporte SDL2 GameController (Xbox/PS), hot-plug e rumble
│   │   ├── persistence.py      # Save atômico JSON, Hangar, Top 5 e 10 conquistas
│   │   ├── sprites.py          # Atlas pixel-art RGBA em cache
│   │   └── vfx.py              # 4 biomas parallax, partículas, EMP e CRT
│   ├── entities/
│   │   ├── player.py           # Nave, dash, overdrive, drones aliados e armas
│   │   ├── alien.py            # 6 classes, Asteroides, Cristais, UFO e 3 Bosses
│   │   ├── barrier.py          # Barreiras defensivas destrutíveis
│   │   └── bullet.py           # Projéteis vetoriais com perfuração
│   ├── game/
│   │   └── world.py            # Simulação pura desacoplada da UI
│   └── ui/
│       ├── components.py       # Botões interativos
│       └── renderer.py         # HUD, menus, Hangar, upgrades e bestiário
└── tests/                      # 35 testes automatizados (entidades, v3, mundo, gamepad e save)
```
