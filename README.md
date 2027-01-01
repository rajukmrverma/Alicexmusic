# Music Bot: setup steps (phone se bhi ho jayega)

Ye bot group mein music chalata hai, admin moderation karta hai, aur
group mein add hote hi welcome card + buttons dikhata hai. "/" dabane par
command list apne aap aati hai.

---

## Step 1: Files GitHub par daalo

Aapke GitHub repo (jaise `music-bot`) mein ye files hona chahiye:

```
main.py
requirements.txt
Dockerfile
.env.example
README.md
.gitignore
bot/  (is folder mein 11 python files)
```

- Purani `main.py`, `requirements.txt`, `Dockerfile` ko nayi files se replace karo.
- `bot/` folder naya add karo.
- Phone par folder upload mushkil hota hai. Agar laptop/PC mil jaye to
  GitHub website par folder drag karke upload karna sabse aasan hai.

**Important:** repo agar public hai to secrets (token, cookies) mat daalna.
Ye sab Railway ke Variables mein daalna hai, file mein nahi.

---

## Step 2: Railway Variables set karo

Railway > aapka service > **Variables** mein ye daalo:

| Variable | Kya daalna hai | Kahan se |
|---|---|---|
| `BOT_TOKEN` | Bot ka token | BotFather |
| `API_ID` | Number | my.telegram.org |
| `API_HASH` | Text | my.telegram.org |
| `STRING_SESSION` | Assistant account ka session (pehle se hai to wahi) | aapka pehla setup |
| `OWNER_ID` | Aapka numeric Telegram ID | @userinfobot |
| `SUPPORT_URL` | Support group ka link | aapka link |
| `UPDATES_URL` | Updates channel ka link | aapka link |
| `DIRECTORY_URL` | Directory ka link | aapka link |
| `BOT_NAME` | Welcome card mein naam (optional) | aapki marzi |
| `YOUTUBE_COOKIES_B64` | YouTube "not a bot" fix (optional, neeche dekho) | dummy account |
| `PREMIUM_EMOJI_ID` | Premium emoji ka ID (optional) | @GetEmojiIdBot |

Variable daalne ke baad Railway khud redeploy karega.

---

## Step 3: Deploy aur logs check karo

1. Railway > **Deployments** mein build complete hone ka wait karo.
2. **Logs** kholo. Ye line dikhni chahiye:
   `Music Bot started as @your_bot_username`
3. Agar `STRING_SESSION nahi hai` warning dikhe to voice chat band hai.
   Step 2 mein STRING_SESSION check karo.

---

## Step 4: BotFather mein ek setting

BotFather kholo, `/setjoingroups` bhejo, bot chuno aur **Enable** karo.
Isse bot group mein add ho paayega.

---

## Step 5: Group setup

1. Bot ko group mein add karo. Welcome card aana chahiye (SUPPORT,
   UPDATES, COMMANDS AND HELP buttons ke saath).
2. Bot ko **Admin** banao. Ye rights do:
   - Delete messages
   - Ban users
   - Invite users via link
   - Manage video chat
   - Add new admins (sirf agar `/promote` chahiye)
3. Assistant account (jiska STRING_SESSION hai) ko group mein add karo.
   Ya bot ko invite link banane ki rights do, bot khud join karwa dega.
4. Group mein **Voice Chat** start karo.
5. Group mein "/" dabao. Command list dikhni chahiye.

---

## Step 6: Test checklist

Ye ek-ek karke check karo:

- [ ] `/ping` : reply aaye
- [ ] `/play tum hi ho` : "Ab chal raha hai" aaye aur voice chat mein gaana chale
- [ ] `/queue` : queue dikhe
- [ ] `/pause`, `/resume` : admin se chale
- [ ] `/skip` : agla gaana chale
- [ ] `/stop` : voice chat se bahar aa jaye
- [ ] Kisi message par reply karke `/ban` : user ban ho
- [ ] `/mute` aur `/tmute 10m` : mute ho
- [ ] `/lock links` karke link bhejo : message delete ho
- [ ] `/tagall` : members ko tag karega

Koi step fail ho to neeche "Problem aur fix" dekho, ya Railway logs bhejo.

---

## Problem aur fix

| Problem | Fix |
|---|---|
| "Sign in to confirm you're not a bot" | Neeche "YouTube cookies" wala step karo |
| "Voice chat join nahi ho paya" | Voice chat on hai? Assistant account group mein hai? |
| "Voice chat chalu nahi hai" | Group mein Voice Chat start karo |
| "STRING_SESSION set nahi hai" | Railway Variables mein STRING_SESSION daalo |
| "/" menu mein commands nahi dikh rahe | Redeploy karo, 1-2 minute wait karo, bot ko group se remove karke dobara add karo |
| Build fail, `tgcrypto` / `gcc` error | Dockerfile mein `build-essential` hona chahiye (latest Dockerfile use karo) |
| Welcome card nahi aaya | Bot admin hai? Logs mein "started" dikha? |
| Bot ne message delete nahi kiya | Bot ko "Delete messages" ki admin right do |
| `/promote` kaam nahi kar raha | Bot ko "Add new admins" right do |
| Restart ke baad warnings/approved list gayi | Railway mein Volume add karo, DATA_DIR=/data rakho (neeche dekho) |

---

## YouTube cookies (optional, lekin zaroori ho sakta hai)

Railway server ko YouTube kabhi "not a bot" bol deta hai. Iska fix:

1. Ek **dummy Google account** banao. Apna main account mat use karo.
2. Desktop browser mein us account se YouTube kholo.
3. "Get cookies.txt LOCALLY" jaisa extension install karo, aur YouTube par
   cookies export karo. File `cookies.txt` banegi.
4. File ko base64 mein badlo (koi online "base64 encode" tool use karo).
5. Result ko Railway Variable `YOUTUBE_COOKIES_B64` mein paste karo.

Ya, sirf text file ho to `YOUTUBE_COOKIES` variable mein seedha paste kar sakte ho.

Cookies kuch hafton mein expire hoti hain. Tab phir se export karna padega.
Cookies kisi ko mat dikhana.

---

## Data save karna (warnings, approved list, rules)

Default mein ye data `data/store.json` mein save hota hai. Railway redeploy
par file reset ho sakti hai. Isse bachne ke liye:

1. Railway > service > **Volumes** > Add Volume, mount path `/data`.
2. Variable add karo: `DATA_DIR=/data`.

---

## Features ki list

Ye sab commands bot ke `/help` board mein bhi milte hain (category aur module ke hisaab se).

- **Music:** /play, /playforce, /pause, /resume, /skip, /stop (ya /end), /queue, /loop, /shuffle, /song, /auth, /unauth, /authusers
- **Moderation:** /ban, /tban, /unban, /banme, /kick, /kickme, /mute, /tmute, /unmute, /purge, /del, /promote, /addadmin, /demote, /pin, /unpin, /warn, /unwarn, /warnings, /welcome, /setwelcome, /nightmode, /zombies, /clearzombies
- **Protection:** /lock, /unlock, /locks, /abuse, /autoaccept, /blacklist, /addblacklist, /unblacklist, /addblsticker, /unblsticker, /approve, /unapprove, /approved, /acceptall
- **Games:** /ttt, /rps, /tod, /leaderboard
- **Tools:** /tts, /font, /givelink, /groupinfo, /info, /id, /feedback, /version, /tagall, /stoptag, /praise, /roast, /react, /superreact, /rules, /setrules, /clearrules, /ping, /stats
- **Guide:** /start, /help (ya `/help ban` jaisa command naam)
- **Owner:** /broadcast

### Board ka look (reference jaisa)

- Group mein add hote hi **THANKS FOR ADDING ME!** card aata hai (SUPPORT, UPDATES, COMMANDS AND HELP buttons ke saath).
- Private `/start` par **WELCOME** card aata hai, neeche ADD ME IN GROUP, REPORT BUG, SUGGEST buttons.
- `/help` par categories (MODERATION, MUSIC, GAMES, TOOLS AND AI, GUIDE, SUDO) aati hain. Category se module aur module se command table.
- `/play` par **FETCHING** aur **BUFFERING** ka progress bar dikhta hai, phir **NOW PLAYING** card pause, skip, stop, loop buttons ke saath.
- Voice chat start hone par **VOICE CHAT LIVE** card aata hai.

### Abhi nahi hai

- Anti-nuke, audio FX (/bass, /speed, /echo, /robot, /radio, /seek), video play (/vplay), channel play (/cplay), /story, /tgm, /post, /graph, /tr, /lang, /settings, /playmode, /autodelete
- Button ke rang (red/green/blue): ye Pyrogram 2.0.106 library mein support nahi hote. Button labels aur emoji se same feel diya gaya hai.
- Exact table image: reference ki table text blocks se banai gayi hai.

## Files ka kaam

- `main.py`: bot start karta hai, command menu set karta hai
- `bot/config.py`: saari settings (env variables se)
- `bot/clients.py`: bot aur assistant account
- `bot/music.py`: queue, voice chat, YouTube search
- `bot/moderation.py`: ban, mute, promote, warn, approve
- `bot/protect.py`: links/stickers lock, gaali filter, join requests
- `bot/general.py`: /start, help buttons, welcome card, tools
- `bot/fun.py`: tagall, praise, roast, reactions
- `bot/texts.py`: board ka data (categories, modules, command tables). Naya command yahin add karo
- `bot/ui.py`: welcome card, help board, progress bar, now playing card ke builders
- `bot/games.py`: tic-tac-toe, rock-paper-scissors, truth or dare, leaderboard
