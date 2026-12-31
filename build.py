#!/usr/bin/env python3
"""從 vibe-guard 的檢查表產生 index.html。用法：python3 build.py [檢查表路徑]"""
import hashlib, html, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "../vibe-guard/docs/從零到上線檢查表.md")
LV = {"◆": 0, "●": 1, "▲": 2}

def md(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<a href="\2">\1</a>', t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    return re.sub(r"`(.+?)`", r"<code>\1</code>", t)

# 每個階段：在做什麼、貼給 AI 的話
STAGE = [
 ("先確認問題值得解決，再決定要不要寫程式。現成的工具或一張表格就能解決的話，這裡就可以停了。",
  "我想解決的問題是：（寫下來）。先不要寫程式，也不要談技術。先問我最近一次遇到這件事的經過、現在怎麼處理、損失多少。問清楚後上網查現成的解法，附網址和查詢日期，再給我 2 到 3 個做法，其中一個不寫程式，並推薦一個。分清楚哪些是我說的、哪些是查到的、哪些是你猜的。"),
 ("把要做的事寫成一頁，AI 和你才有同一個標準可以對。沒寫下來的部分，AI 會自己替你決定。",
  "幫我把需求寫成一頁 SPEC.md：給誰用、這一版做什麼、不做什麼、會存哪些資料和理由。每個功能都要有驗收條件，寫成「做了什麼，會看到什麼」。不確定的地方問我，不要自己決定。"),
 ("資料怎麼存、誰能看什麼，寫完之後很難改，所以先畫出來看過。",
  "先不要寫程式。根據 SPEC.md 用 Mermaid 畫出架構圖、ER 圖，以及核心流程的時序圖，失敗的情況也要畫。另外列一張權限表：每種角色對每種資料能看、能改、能刪什麼。有取捨的地方，說明你的選擇和理由。"),
 ("寫第一個功能之前，先準備好存檔、金鑰的放法和自動檢查。",
  "幫這個專案做好開局：初始化 git，設定 .gitignore 排除 .env，建立 .env.example，寫一份 AGENTS.md 說明架構、慣例和測試方式。再設定一個指令，可以一次跑完型別檢查、lint 和測試。"),
 ("一次做一件事，做完確認能跑就存檔。改動小，才看得完，也退得回去。",
  "這次只做一件事：（寫下來）。先找專案裡有沒有現成的函式可以用，再告訴我你打算改哪些檔案、怎麼改，等我同意才動手。做完實際跑一次，告訴我哪些驗證過、哪些還沒有。不要改測試來配合程式碼。"),
 ("畫面正常不代表是對的。這一步要找證據，尤其是失敗和越權的情況。",
  "你沒有參與這個專案的開發，現在請你審查它。只報告會真的出錯的問題，每個都附上檔案位置、觸發條件和後果，不要給風格建議。先看登入、權限、付款和刪改資料。特別檢查：A 使用者能不能讀到或改到 B 的資料。"),
 ("確認出事時你會知道，而且退得回去。",
  "幫我準備上線：列出正式環境需要的環境變數名稱，不要寫出值；說明怎麼退回上一版、怎麼還原備份，並陪我各實際演練一次；確認錯誤監控真的會通知我。"),
 ("上線後才會遇到真實的使用情況。漏掉的錯，要變成下一次的檢查。",
  "線上出了問題：（現象、開始時間）。先告訴我怎麼最快恢復，例如退回上一版，再查原因。修好後補一個能重現這個問題的測試，並說明前面哪一步應該擋下它。"),
]
# 為什麼要做：以項目開頭的文字比對，對不到就報錯
WHY = {
 "**深度**": "「你會不會想用」得到的多半是客氣話。真實發生過的事，才看得出有多痛。",
 "寫下**這一版不做什麼**": "AI 加功能很快，沒寫清楚就會越做越多，要檢查的也跟著變多。",
 "登入、付款、寄信用現成服務": "密碼和卡號外洩的後果很嚴重，專門的服務已經處理好這些細節。",
 "▲權限表": "越權的錯通常不會讓畫面壞掉，沒有先寫清楚，很難發現它錯了。",
 "金鑰放環境變數": "金鑰進了 git，之後刪掉檔案，歷史紀錄裡還是找得到。",
 "付費服務設預算上限": "程式寫錯或金鑰被盜用時，費用可能在一夜之間暴增。",
 "修 bug 先講根本原因": "把錯誤包起來只是看不到，問題還在，之後會在別的地方出現。",
 "新套件先確認真的存在": "AI 可能寫出不存在的套件名稱，有人會搶先註冊這些名字，放進惡意程式。",
 "程式碼和 git 歷史裡沒有金鑰": "已經公開過的金鑰要當成別人已經拿到，所以先作廢，再清歷史。",
 "GitHub、託管平台、網域": "這些帳號被盜，對方可以直接改你的網站和資料，程式寫得再安全也擋不住。",
 "資料庫和檔案空間沒有對外公開": "Supabase、Firebase 這類服務，瀏覽器裡的金鑰本來就是公開的，擋住別人靠的是權限規則。",
 "使用者填網址、由後端去抓": "後端在內部網路裡，別人可以借它去讀外面連不到的服務或雲端金鑰。",
 "輸入在後端再驗一次": "前端的檢查可以繞過，任何人都能直接呼叫你的 API。",
 "**用 A 帳號直接打 API": "畫面上看不到 B 的資料，不代表 API 不會給。把網址或請求裡的編號換掉，試一次就知道。",
 "用手機測首頁和核心頁": "你的電腦和網路通常比使用者的快，只在自己電腦上測，看不出慢。",
 "列表要分頁": "測試時只有十筆資料，怎麼寫都快。資料多了才會慢，AI 也常漏掉這一點。",
 "有用快取的話": "快取設錯，可能把 A 的個人頁面拿給 B 看。",
 "AI 碰不到正式資料庫": "AI 會誤判自己連的是測試還是正式環境，刪掉的資料不一定救得回來。",
 "金額用整數或精確小數": "用浮點數算，0.1 加 0.2 不會剛好等於 0.3，累積起來帳會對不上。",
 "會寄信的，設好": "沒設好的話，驗證信和收據很容易被當成垃圾信。",
 "選一個數字": "做完上線不代表問題解決了。沒人用的話，早點知道才能早點改或停。",
 "列出單點": "多跑一份後端，資料庫還是只有一個，資料庫壞了照樣全停。",
 "資料庫用會自動切換": "備援會跟著同步，誤刪的資料在備援上也會被刪掉，所以不能代替備份。",
 "呼叫外部服務要設逾時": "沒有逾時，對方變慢時請求會一直堆著，最後拖垮你自己的服務。",
 "壓真實的流程": "首頁常有快取，撐得住不代表要讀寫資料庫的流程也撐得住。",
 "壓完檢查資料": "很多人同時操作才會出現的錯，平常一個人測不出來。",
 "是否付款成功，以金流後端通知為準": "付款後跳回的成功頁，使用者可以自己打開，不能當成付款證明。",
 "同一則通知收到兩次": "金流沒收到你的回應時通常會重送，重複收到通知是正常情況。",
 "知道怎麼回到上一版": "出事時才找按鈕，會多花時間，也容易按錯。",
 "自動備份開啟": "沒有還原過的備份，不知道能不能用。",
}
# 不能上線的情況 → 對應的檢查項（開頭文字）與適用條件
GATE = [
 ("金鑰曾外洩但還沒作廢", "程式碼和 git 歷史裡沒有金鑰", "0"),
 ("付費服務沒有任何上限或告警", "付費服務設預算上限", "0"),
 ("不知道怎麼退回上一版", "知道怎麼回到上一版", "1"),
 ("不登入就能讀寫資料庫或私人檔案", "資料庫和檔案空間沒有對外公開", "1"),
 ("A 能讀到或改到 B 的資料", "**用 A 帳號直接打 API", "2"),
 ("有真實資料，但沒有還原過的備份", "自動備份開啟", "2"),
 ("高風險流程沒有人說得清楚", "高風險的程式碼，有人能說清楚", "2"),
]

# 時間不夠先做的
TOP = ["金鑰放環境變數", "付費服務設預算上限", "AI 碰不到正式資料庫", "程式碼和 git 歷史裡沒有金鑰", "資料庫和檔案空間沒有對外公開",
       "**用 A 帳號直接打 API", "高風險流程有自動測試", "高風險的程式碼，有人能說清楚", "知道怎麼回到上一版", "有錯誤監控", "自動備份開啟"]
topped = set()

src = open(SRC, encoding="utf-8").read()
parts = re.split(r"^## ", src, flags=re.M)
stages, refs, bad = [], [], []
for p in parts[1:]:
    title, _, body = p.partition("\n")
    m = re.match(r"階段 (\d)：(.+)", title)
    if m:
        groups, cur, passed = [], ["", "", []], ""
        groups.append(cur)
        for l in body.splitlines():
            if l.startswith("### "):
                name = l[4:]; cond = "pay" if name.startswith("收款") else "ai" if name.startswith("AI 功能") else "ha" if name.startswith("高可用") else ""
                cur = [re.sub(r"（.*", "", name), cond, []]; groups.append(cur)
            elif l.startswith("- [ ] "):
                cur[2].append((l[6], l[8:]))
            elif "過關條件**：" in l and not passed:
                passed = l.split("**：", 1)[1]
            elif l.startswith("- ") and "壞習慣" in body and int(m[1]) == 4:
                bad.append(l[2:])
        stages.append((int(m[1]), m[2], [g for g in groups if g[2]], passed))
    elif title.startswith("依據"):
        refs = [l[2:] for l in body.splitlines() if l.startswith("- ")]
assert len(stages) == len(STAGE) == 8 and bad and refs

used, gate_ids = set(), {}
def item(si, mark, text):
    iid = "i" + hashlib.sha1(f"{si}{text}".encode()).hexdigest()[:8]
    why = ""
    for k, v in WHY.items():
        if text.startswith(k.lstrip("▲")):
            used.add(k); why = f'<p class="why">{md(v)}</p>'
    for t, k, _ in GATE:
        if text.startswith(k): gate_ids[t] = iid
    top = [k for k in TOP if text.startswith(k)]; topped.update(top)
    return (f'<li data-lv="{LV[mark]}"{" data-top" if top else ""}><input type="checkbox" id="{iid}"><div><label for="{iid}">{md(text)}</label>{why}</div></li>')

nav, main = "", ""
for n, name, groups, passed in stages:
    intro, prompt = STAGE[n]
    nav += f'<a href="#s{n}" data-s="{n}"><span>{name}</span><i></i></a>'
    g = ""
    for gn, cond, items in groups:
        g += f'<div class="group"{f" data-if={cond}" if cond else ""}>' + (f"<h3>{gn}</h3>" if gn else "")
        g += "<ul>" + "".join(item(n, *x) for x in items) + "</ul></div>"
    extra = ""
    if n == 2: extra = "@@UPTIME@@@@DIAGRAMS@@"
    if n == 4: extra = '<div class="bad"><h3>AI 這樣做，就請它重來</h3><ul>' + "".join(f"<li>{md(b)}</li>" for b in bad) + "</ul></div>"
    if n == 5: extra = "@@REVIEW@@"
    done = f'<p class="pass"><b>做到這樣才往下</b>{md(passed)}</p>' if passed else ""
    main += (f'<section class="stage" id="s{n}"><header><h2>{name}</h2><p>{intro}</p></header>{g}{extra}{done}'
             f'<details class="prompt"><summary>貼給 AI 的話</summary><p>{html.escape(prompt)}</p><button type="button" class="copy">複製</button></details></section>')
assert not set(WHY) - used, set(WHY) - used
assert topped == set(TOP), set(TOP) - topped
assert len(gate_ids) == len(GATE), gate_ids
gate = "".join(f'<li data-min="{lv}" data-for="{gate_ids[t]}"><a href="#{gate_ids[t]}">{t}</a></li>' for t, _, lv in GATE)
out = open(os.path.join(HERE, "template.html"), encoding="utf-8").read()
for k, v in {"NAV": nav, "STAGES": main, "GATE": gate, "REFS": "".join(f"<li>{md(r)}</li>" for r in refs),
             "UPTIME": open(os.path.join(HERE, "uptime.html"), encoding="utf-8").read(),
             "DIAGRAMS": open(os.path.join(HERE, "diagrams.html"), encoding="utf-8").read(),
             "REVIEW": open(os.path.join(HERE, "review.html"), encoding="utf-8").read()}.items():
    out = out.replace(f"@@{k}@@", v)
assert "@@" not in out
open(os.path.join(HERE, "index.html"), "w", encoding="utf-8").write(out)
print("index.html", len(out), "bytes；項目", out.count('type="checkbox" id="i'))
