"""Command menu (group mein '/' dabane par dikhta hai) aur help ke texts."""

# (command name, description). Name sirf chhote letters/numbers/underscore.
COMMANDS = [
    ("start", "Bot shuru karo aur welcome card dekho"),
    ("help", "Sare commands aur help menu"),
    ("play", "Gaana chalao ya queue mein daalo (naam ya link)"),
    ("playforce", "Admin: gaana abhi chalao, queue ke aage"),
    ("pause", "Admin: gaana pause karo"),
    ("resume", "Admin: gaana wapas chalu karo"),
    ("skip", "Admin: agla gaana chalao"),
    ("stop", "Admin: gaana band karo aur queue khaali karo"),
    ("end", "Admin: stop ka alias"),
    ("queue", "Queue dekho"),
    ("loop", "Admin: gaana repeat karo (/loop 3 ya /loop off)"),
    ("shuffle", "Admin: queue shuffle karo"),
    ("song", "Gaane ki mp3 file download karke bhejo"),
    ("ban", "Admin: user ko ban karo (reply ya @username)"),
    ("tban", "Admin: time ke liye ban (/tban 2h)"),
    ("unban", "Admin: ban hatao"),
    ("kick", "Admin: user ko group se kick karo"),
    ("mute", "Admin: user ko mute karo"),
    ("tmute", "Admin: time ke liye mute (/tmute 30m)"),
    ("unmute", "Admin: mute hatao"),
    ("promote", "Admin: user ko admin banao"),
    ("addadmin", "Admin: promote ka alias"),
    ("demote", "Admin: admin rights hatao"),
    ("purge", "Admin: reply se ab tak ke messages delete karo"),
    ("del", "Admin: reply wala message delete karo"),
    ("warn", "Admin: warning do (3 warning par ban)"),
    ("unwarn", "Admin: warnings clear karo"),
    ("warnings", "User ki warnings dekho"),
    ("approve", "Admin: user ko approve karo (filters se bacha rahega)"),
    ("unapprove", "Admin: approve hatao"),
    ("approved", "Approved users ki list"),
    ("acceptall", "Admin: pending join requests sab approve karo"),
    ("autoaccept", "Admin: auto request accept on/off"),
    ("auth", "Admin: user ko music control ki permission do"),
    ("unauth", "Admin: music permission hatao"),
    ("authusers", "Music permission wale users"),
    ("lock", "Admin: links ya stickers lock karo"),
    ("unlock", "Admin: lock hatao"),
    ("locks", "Lock aur protection ka status"),
    ("abuse", "Admin: abuse protection on/off"),
    ("setrules", "Admin: group rules set karo"),
    ("rules", "Group rules dekho"),
    ("clearrules", "Admin: rules hatao"),
    ("tagall", "Admin: sab members ko tag karo"),
    ("stoptag", "Admin: tagging band karo"),
    ("praise", "Reply karke kisi ki taareef karo"),
    ("roast", "Reply karke mazaak mein roast karo"),
    ("react", "Reply message par emoji reaction"),
    ("superreact", "Reply message par super (big) reaction"),
    ("tts", "Text ko voice message mein badlo"),
    ("font", "Text ko fancy font mein badlo"),
    ("ping", "Bot ki speed aur uptime"),
    ("stats", "Bot ke stats"),
    ("id", "User aur chat ki ID"),
    ("info", "User ki info (reply ya @username)"),
    ("feedback", "Owner ko feedback bhejo"),
]

HELP = {
    "menu": "📖 <b>Commands and Help</b>\n\nNeeche se section chuno:",
    "music": (
        "🎵 <b>Music</b>\n"
        "/play naam ya link: gaana queue mein\n"
        "/playforce: admin, gaana abhi chalao\n"
        "/pause, /resume: admin\n"
        "/skip: admin, agla gaana\n"
        "/stop or /end: admin, band karo\n"
        "/queue: queue dekho\n"
        "/loop 3 or /loop off: admin, repeat\n"
        "/shuffle: admin, queue shuffle\n"
        "/song naam: mp3 download"
    ),
    "admin": (
        "👮 <b>Admin</b>\n"
        "/ban, /tban 2h, /unban\n"
        "/kick, /mute, /tmute 30m, /unmute\n"
        "/promote (ya /addadmin), /demote\n"
        "/purge (reply se), /del (reply par)\n"
        "/warn, /unwarn, /warnings\n"
        "/approve, /unapprove, /approved\n"
        "/auth, /unauth, /authusers (music permission)"
    ),
    "protect": (
        "🛡 <b>Protection</b>\n"
        "/lock links or /lock stickers\n"
        "/unlock links, /locks (status)\n"
        "/abuse on or off: gaali par delete + warning\n"
        "/autoaccept on or off: join request auto accept\n"
        "/acceptall: pending requests sab approve\n"
        "/setrules, /rules, /clearrules"
    ),
    "fun": (
        "🎉 <b>Fun</b>\n"
        "/tagall: sab ko tag karo, /stoptag: rok do\n"
        "/praise, /roast: reply karke\n"
        "/react 🔥, /superreact 🔥: reply par reaction\n"
        "/tts text: voice message\n"
        "/font text: fancy font"
    ),
    "tools": (
        "🧰 <b>Tools</b>\n"
        "/ping: speed aur uptime\n"
        "/stats: bot stats\n"
        "/id: user aur chat ID\n"
        "/info: user ki info\n"
        "/feedback message: owner ko bhejo"
    ),
    "usage": (
        "📘 <b>How to use</b>\n"
        "1. Bot ko group mein add karo aur admin banao. Rights do: delete messages, ban users, "
        "invite users, manage video chat.\n"
        "2. Group mein Voice Chat start karo.\n"
        "3. <code>/play gaane ka naam</code> likho.\n"
        "4. Control ke liye <code>/skip</code>, <code>/pause</code>, <code>/stop</code> (admin)."
    ),
}
