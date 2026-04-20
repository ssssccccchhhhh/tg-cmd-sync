# tg-cmd-sync

Telegram 봇의 slash command 자동완성 메뉴를 YAML 한 파일로 관리하는 CLI.

`setMyCommands` / `getMyCommands` / `deleteMyCommands` API 를 `default` + `all_private_chats` + `all_group_chats` 스코프에 한 번에 적용. 프로젝트마다 bot 이 늘어나도 yaml 만 추가하면 끝.

## 설치

```bash
pipx install git+https://github.com/ssssccccchhhhh/tg-cmd-sync.git
```

업그레이드:
```bash
pipx upgrade tg-cmd-sync
```

pipx 없으면:
```bash
pip install --user git+https://github.com/ssssccccchhhhh/tg-cmd-sync.git
```

## 사용법

### 1. 프로젝트에 commands.yaml 작성

```yaml
# scripts/telegram-commands.yaml
commands:
  - command: status
    description: 현재 상태
  - command: pause
    description: 알림 일시중지
  - command: help
    description: 도움말

# 선택: 특정 스코프만 등록하고 싶으면
scopes:
  - default
  - all_group_chats

# 선택: 봇 토큰을 담은 env var 이름을 바꾸고 싶으면
bot_token_env: MY_BOT_TOKEN
```

### 2. 등록

```bash
export TELEGRAM_BOT_TOKEN='1234567:AAF...'
tg-cmd-sync set scripts/telegram-commands.yaml
```

출력 예:
```
✅ scope=default: 3 commands registered
✅ scope=all_private_chats: 3 commands registered
✅ scope=all_group_chats: 3 commands registered

  /status — 현재 상태
  /pause — 알림 일시중지
  /help — 도움말
```

### 3. 현재 등록 상태 확인

```bash
tg-cmd-sync list
tg-cmd-sync list --scope all_group_chats
```

### 4. 모두 삭제

```bash
tg-cmd-sync clear
tg-cmd-sync clear --scope all_group_chats --dry-run
```

### 5. 실제 호출 전 payload 확인

```bash
tg-cmd-sync set scripts/telegram-commands.yaml --dry-run
```

## YAML 스키마

| 키 | 필수 | 기본값 | 설명 |
|---|---|---|---|
| `commands` | ✅ | — | 명령어 리스트 (`command` + `description`) |
| `scopes` | ❌ | `[default, all_private_chats, all_group_chats]` | 등록할 Telegram 스코프 |
| `bot_token_env` | ❌ | `TELEGRAM_BOT_TOKEN` | 토큰을 담은 환경변수 이름 |

지원 스코프: `default`, `all_private_chats`, `all_group_chats`, `all_chat_administrators`

## 왜 세 스코프 모두 등록하나

일부 Telegram 클라이언트는 스코프별 캐시를 공격적으로 가지고 있어 `default` 만 등록하면 그룹 `/` 자동완성이 느리게 (또는 아예) 안 반영되는 경우가 있음. 세 스코프 모두 명시 등록해 즉시 반영 보장.

## 예시 프로젝트

- [hyrox-ticket-alert](https://github.com/ssssccccchhhhh/hyrox-ticket-alert) — `scripts/telegram-commands.yaml`
- [cgv-imax-notification](https://github.com/ssssccccchhhhh/cgv-imax-notification) — `scripts/telegram-commands.yaml`

## 라이선스

MIT
