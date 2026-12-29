# LFS Race Engineer for your assistant

This plugin lets the assistant that you already use read your laps, stints, setups and
races in [Live for Speed](https://www.lfs.net/), both what you have recorded and the
session of this moment. You ask in the assistant's own window, in your language, and it
answers with your figures.

## What you need

[LFS Race Engineer](https://github.com/fermga/LFS-Race-Engineer/releases/latest) 0.8.0 or
later on the same PC, installed with its Windows installer. The plugin brings no program:
it finds the installed one and starts it.

## You may not need the plugin

*Studio* connects ChatGPT, Claude, Claude Code, Antigravity, GitHub Copilot, Grok Build,
LM Studio Bionic and LM Studio with one button. Press the round button with the engineer,
at the bottom right of the window, and then **Connect**.

The plugin does the same for those who prefer to keep it with their other plugins. One of
the two ways is enough.

## Install it

| Assistant | Steps |
| --- | --- |
| Claude Code | `/plugin marketplace add fermga/LFS-Race-Engineer`, `/plugin install lfs-race-engineer@lfs-race-engineer` and `/reload-plugins` |
| Claude for Windows | *Customize*, *Plugins*, *Add*, *Add marketplace*: `fermga/LFS-Race-Engineer`. For Cowork, when it works on your PC, and for Code. The normal chat does not use plugins that start a program: connect it from Studio |
| ChatGPT and Codex | `codex plugin marketplace add fermga/LFS-Race-Engineer` and `codex plugin add lfs-race-engineer@lfs-race-engineer` in a terminal. Close the assistant and open it again |
| Visual Studio Code | *Chat: Install Plugin from Source* in the command palette: `fermga/LFS-Race-Engineer` |
| GitHub Copilot in a terminal | `copilot plugin marketplace add fermga/LFS-Race-Engineer` and `copilot plugin install lfs-race-engineer@lfs-race-engineer` |
| Grok Build | Copy this folder to `%USERPROFILE%\.cursor\plugins\local\lfs-race-engineer` and open it again |
| Antigravity | Copy this folder to `%USERPROFILE%\.gemini\config\plugins\lfs-race-engineer` and open it again |

Any other assistant that takes [Agent Plugins](https://agent-plugins.org/) can use this
folder as it is.

## Let it read

The first time, the assistant answers that you have not let it read yet. Open Studio and
press the round button with the engineer: the card says who is asking. Press **Allow** and
ask again.

## What it can do

It reads your laps, tells you what it finds and can open one of them in Studio. It cannot
change a setup, a lap or a setting, and it does not drive. What it reads goes to the
company of your assistant, like the rest of your conversation with it. During a race that
includes the names of the other drivers.

To end it, press **Disconnect** on the same card or remove the plugin from the assistant.
