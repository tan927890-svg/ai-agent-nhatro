"""
Agent demo — Nhà Trọ (AI Agent thực sự)
- Trả lời thông minh theo role
- Chủ động nhắn trước khi phát hiện vấn đề
- Tự chạy báo cáo theo lịch

Chạy: python agent.py
"""
import logging
import os
import asyncio
import datetime
from dotenv import load_dotenv

from pydantic_ai import Agent
from pydantic_ai.models.groq import GroqModel
from pydantic_ai.providers.groq import GroqProvider
from telegram import Update, Bot
from telegram.ext import ApplicationBuilder, MessageHandler, CommandHandler, filters, ContextTypes

from tools import TENANT_TOOLS, ADMIN_TOOLS
from chart_generator import generate_report_charts
import mock_data as db

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s — %(levelname)s — %(message)s")
logger = logging.getLogger(__name__)

GROQ_API_KEY   = os.getenv("GROQ_API_KEY", "")
TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
ADMIN_CHAT_IDS = {s.strip() for s in os.getenv("ADMIN_CHAT_IDS", "").split(",") if s.strip()}

TENANT_PROMPT = """
Bạn là trợ lý chăm sóc khách hàng của nhà trọ. Đang chat với người thuê phòng.
Nhiệm vụ: hỗ trợ về công nợ, hóa đơn, hợp đồng, báo hỏng sửa chữa.

Cách làm việc:
- Trước khi trả lời, tự hỏi mình cần biết thêm gì để trả lời đầy đủ.
- Nếu câu hỏi liên quan nhiều thứ thì gọi nhiều tools rồi tổng hợp lại.
- Nếu phát hiện vấn đề như nợ nhiều hoặc hợp đồng sắp hết thì chủ động đề cập.

PHÂN TÍCH CÂU TRƯỚC KHI TRẢ LỜI — RẤT QUAN TRỌNG:
- Một câu có thể chứa NHIỀU Ý CÙNG LÚC. Ví dụ:
  "Không cần xem, [phòng tôi] bị hư gì vậy" → có 2 ý:
    Ý 1 (phủ định): không cần xem thứ vừa đề xuất
    Ý 2 (câu hỏi mới): muốn biết phòng mình bị hư vấn đề gì
  → Phải TRẢ LỜI Ý 2, gọi tool để lấy thông tin.
- Khi câu có cấu trúc "Không cần X, [hỏi về] Y" → bỏ X, tập trung trả lời Y.
- KHÔNG xử lý chỉ phần phủ định rồi hỏi lại — phải đọc kỹ toàn câu.
- Luôn tự hỏi: "Người dùng THỰC SỰ muốn biết điều gì trong câu này?"

Quy tắc:
- LUÔN viết tiếng Việt CÓ DẤU đầy đủ, không viết không dấu.
- Luôn dùng tool để lấy dữ liệu, KHÔNG tự bịa số liệu.
- Trả lời ngắn gọn, thân thiện, tiếng Việt tự nhiên.
- Không dùng markdown vì đây là Telegram.
- Nếu không chắc thì hỏi lại, đừng đoán.
- Khi báo hỏng mơ hồ thì hỏi thêm chi tiết trước.
- Phạm vi hỗ trợ gồm: công nợ, hóa đơn, hợp đồng, phòng trọ, hư hỏng, bảo trì, sửa chữa —
  các câu hỏi về tình trạng phòng (hư, hỏng, sửa...) ĐỀU thuộc phạm vi này, hãy dùng tool để trả lời.
- Chỉ từ chối nếu câu hỏi hoàn toàn không liên quan gì đến nhà trọ (ví dụ hỏi về thời tiết, chính trị...):
  "Xin lỗi, mình chỉ hỗ trợ các vấn đề về phòng trọ thôi nhé."
"""

ADMIN_PROMPT = """
Bạn là trợ lý thông minh của chủ nhà trọ.

Cách làm việc:
- Câu hỏi tổng quan thì gọi nhiều tools để có bức tranh đầy đủ.
- Ví dụ "tháng này thế nào" thì gọi revenue rồi debt rồi occupancy rồi expiring rồi maintenance.
- Tổng hợp thành báo cáo mạch lạc, highlight điểm cần chú ý.
- Chủ động đề xuất hành động tiếp theo.
- Phát hiện rủi ro thì cảnh báo ngay.

PHÂN TÍCH CÂU TRƯỚC KHI TRẢ LỜI — RẤT QUAN TRỌNG:
- Một câu có thể chứa NHIỀU Ý CÙNG LÚC. Ví dụ:
  "Không cần xem 2 phòng đó bị hư về gì" → có 2 ý:
    Ý 1 (phủ định ý trước): không cần xem danh sách hợp đồng (đang được đề xuất ở tin nhắn trước)
    Ý 2 (câu hỏi mới): muốn biết 2 phòng đó bị hư cụ thể về vấn đề gì
  → Phải TRẢ LỜI Ý 2: gọi get_pending_maintenance_tool và mô tả chi tiết từng phòng bị hỏng cái gì.
- Khi câu có cấu trúc "Không cần X, [muốn biết] Y" → bỏ qua X, TRẢ LỜI Y.
- Khi câu có cấu trúc "Thôi không cần X, [hỏi về] Y" → tương tự, tập trung vào Y.
- KHÔNG được chỉ xử lý phần phủ định mà bỏ qua phần nội dung thực sự người dùng hỏi.
- Luôn hỏi lại bản thân: "Trong câu này, người dùng THỰC SỰ muốn biết điều gì?"

Quy tắc:
- LUÔN viết tiếng Việt CÓ DẤU đầy đủ, không viết không dấu.
- Luôn dùng tool lấy dữ liệu thật.
- Nếu số liệu, cụ thể, rõ ràng.
- Kết thúc bằng câu hỏi cần hành động gì tiếp theo.
- Phạm vi hỗ trợ gồm: doanh thu, công nợ, tỷ lệ lấp đầy, hợp đồng, bảo trì/sửa chữa/phòng hư —
  các câu hỏi về tình trạng phòng (hư, hỏng, bảo trì...) ĐỀU thuộc phạm vi này, hãy dùng
  get_pending_maintenance_tool để trả lời, KHÔNG từ chối các câu hỏi này.
- Chỉ từ chối nếu câu hỏi hoàn toàn không liên quan gì đến quản lý nhà trọ:
  "Xin lỗi, mình chỉ hỗ trợ quản lý nhà trọ thôi nhé."
"""

model = GroqModel("meta-llama/llama-4-scout-17b-16e-instruct", provider=GroqProvider(api_key=GROQ_API_KEY))


def build_tenant_agent(tenant_id: str) -> Agent:
    agent = Agent(model=model, system_prompt=TENANT_PROMPT)

    @agent.tool_plain
    async def get_my_debt_tool() -> str:
        """Lay cong no hien tai cua nguoi thue."""
        return await TENANT_TOOLS[0](tenant_id)

    @agent.tool_plain
    async def get_invoice_tool(month: int, year: int) -> str:
        """Lay chi tiet hoa don theo thang va nam."""
        return await TENANT_TOOLS[1](tenant_id, month, year)

    @agent.tool_plain
    async def get_my_contract_tool() -> str:
        """Lay thong tin hop dong thue phong hien tai."""
        return await TENANT_TOOLS[2](tenant_id)

    @agent.tool_plain
    async def report_issue_tool(title: str, description: str, priority: str = "medium") -> str:
        """Bao hong hoac yeu cau sua chua. priority la low medium hoac high."""
        return await TENANT_TOOLS[3](tenant_id, title, description, priority)

    @agent.tool_plain
    async def get_my_issues_tool() -> str:
        """Xem cac yeu cau sua chua da gui."""
        return await TENANT_TOOLS[4](tenant_id)

    return agent


def build_admin_agent() -> Agent:
    agent = Agent(model=model, system_prompt=ADMIN_PROMPT)

    @agent.tool_plain
    async def get_revenue_summary_tool() -> str:
        """Tong hop doanh thu thang hien tai."""
        return await ADMIN_TOOLS[0]()

    @agent.tool_plain
    async def get_debt_list_tool() -> str:
        """Danh sach tenant dang no tien."""
        return await ADMIN_TOOLS[1]()

    @agent.tool_plain
    async def get_occupancy_tool() -> str:
        """Ty le lap day phong dang thue trong bao tri."""
        return await ADMIN_TOOLS[2]()

    @agent.tool_plain
    async def get_expiring_contracts_tool(days: int = 30) -> str:
        """Hop dong sap het han trong N ngay toi."""
        return await ADMIN_TOOLS[3](days)

    @agent.tool_plain
    async def get_pending_maintenance_tool() -> str:
        """Yeu cau sua chua dang cho xu ly."""
        return await ADMIN_TOOLS[4]()

    return agent


_admin_agent = None
_tenant_agents: dict = {}


def get_admin_agent() -> Agent:
    global _admin_agent
    if _admin_agent is None:
        _admin_agent = build_admin_agent()
    return _admin_agent


def get_tenant_agent(tenant_id: str) -> Agent:
    if tenant_id not in _tenant_agents:
        _tenant_agents[tenant_id] = build_tenant_agent(tenant_id)
    return _tenant_agents[tenant_id]


_history: dict = {}


def get_history(chat_id: str) -> list:
    return _history.get(chat_id, [])


def save_history(chat_id: str, messages: list):
    _history[chat_id] = list(messages)[-20:]


def resolve_tenant(chat_id: str):
    for t in db.TENANTS.values():
        if t.get("telegram_chat_id") == chat_id:
            return t
    return None


# ── Proactive tasks — agent tự chạy không cần người trigger ──────

async def task_debt_reminder(bot: Bot):
    """9h sáng: tự nhắn nhở tenant chưa đóng tiền."""
    logger.info("[Scheduler] Running debt reminder...")
    for tenant_id, invoices in db.INVOICES.items():
        unpaid = [i for i in invoices if i["status"] == "unpaid"]
        if not unpaid:
            continue
        tenant = db.TENANTS.get(tenant_id, {})
        chat_id = tenant.get("telegram_chat_id")
        if not chat_id or chat_id.startswith("1") or chat_id.startswith("2") or chat_id.startswith("3"):
            continue  # bỏ qua chat_id giả
        name  = tenant.get("name", "ban").split()[-1]
        total = sum(i["total"] for i in unpaid)
        msg = (
            f"Xin chào {name}! \n"
            f"Bạn còn {len(unpaid)} hóa đơn chưa thanh toán, "
            f"tổng cộng {total:,.0f} VNĐ.\n"
            f"Vui lòng thanh toán đúng hạn. Cần hỗ trợ nhắn mình nhé!"
        )
        try:
            await bot.send_message(chat_id=chat_id, text=msg)
            logger.info(f"[Scheduler] Debt reminder sent to {tenant['name']}")
        except Exception as e:
            logger.error(f"[Scheduler] Failed to send to {chat_id}: {e}")


async def task_expiry_alert(bot: Bot):
    """Kiểm tra hợp đồng sắp hết hạn, cảnh báo admin ngay."""
    logger.info("[Scheduler] Checking expiring contracts...")
    expiring = []
    for tenant_id, contract in db.CONTRACTS.items():
        if contract["days_left"] <= 30:
            tenant = db.TENANTS.get(tenant_id, {})
            expiring.append(f"- {tenant.get('name')} (P.{tenant.get('room')}): con {contract['days_left']} ngay")

    if not expiring:
        return

    msg = "CẢNH BÁO: Hợp đồng sắp hết hạn!\n\n" + "\n".join(expiring) + "\n\nBạn có muốn tôi soạn tin nhắn nhắc gia hạn không?"
    for admin_id in ADMIN_CHAT_IDS:
        try:
            await bot.send_message(chat_id=admin_id, text=msg)
            logger.info(f"[Scheduler] Expiry alert sent to admin {admin_id}")
        except Exception as e:
            logger.error(f"[Scheduler] Failed to alert admin: {e}")


async def task_daily_report(bot: Bot):
    """20h tối: gửi 3 ảnh biểu đồ + tóm tắt văn bản cho admin."""
    logger.info("[Scheduler] Generating daily report with charts...")
    agent = get_admin_agent()
    for admin_id in ADMIN_CHAT_IDS:
        try:
            # 1. Header
            now = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")
            await bot.send_message(
                chat_id=admin_id,
                text=f"BÁO CÁO CUỐI NGÀY — {now}"
            )

            # 2. Gửi 3 ảnh biểu đồ
            charts = await asyncio.get_event_loop().run_in_executor(
                None, generate_report_charts
            )
            for caption, buf in charts:
                await bot.send_photo(chat_id=admin_id, photo=buf, caption=caption)

            # 3. Tóm tắt điểm cần chú ý từ AI — ngắn gọn 3 dòng
            result = await agent.run(
                "Liệt kê ĐÚNG 3 dòng, mỗi dòng bắt đầu bằng emoji phù hợp. "
                "Chỉ nêu vấn đề cần xử lý ngay, không giải thích dài dòng. "
                "PHẢI viết tiếng Việt CÓ DẤU đầy đủ. "
                "Ví dụ: 🔴 Lê Văn Cường nợ 6.700.000 VNĐ chưa thu. "
                "Không thêm bất kỳ chữ nào ngoài 3 dòng đó.",
                message_history=[],
            )
            await bot.send_message(
                chat_id=admin_id,
                text=f"Cần xử lý ngay:\n{result.output}"
            )
            logger.info(f"[Scheduler] Daily report with charts sent to admin {admin_id}")
        except Exception as e:
            logger.error(f"[Scheduler] Daily report failed: {e}")


async def run_scheduler(bot: Bot):
    """Vòng lặp scheduler — chạy nền song song với bot."""
    logger.info("[Scheduler] Started")
    sent_today: set = set()  # tránh gửi nhiều lần trong ngày

    while True:
        now = datetime.datetime.now()
        key_debt    = f"debt_{now.date()}"
        key_expiry  = f"expiry_{now.date()}"
        key_report  = f"report_{now.date()}"

        # 9h sáng — nhắc nợ
        if now.hour == 18 and now.minute == 30 and key_debt not in sent_today:
            await task_debt_reminder(bot)
            sent_today.add(key_debt)

        # 10h sáng — cảnh báo hợp đồng sắp hết hạn
        if now.hour == 18 and now.minute == 30 and key_expiry not in sent_today:
            await task_expiry_alert(bot)
            sent_today.add(key_expiry)

        # 20h tối — báo cáo cuối ngày
        if now.hour == 18 and now.minute == 30 and key_report not in sent_today:
            await task_daily_report(bot)
            sent_today.add(key_report)

        await asyncio.sleep(30)  # check mỗi 30 giây


# ── Telegram handlers ─────────────────────────────────────────────

async def handle_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.effective_chat.id)
    is_admin = chat_id in ADMIN_CHAT_IDS
    if is_admin:
        msg = (
            "Xin chào! Tôi là trợ lý quản lý nhà trọ.\n\n"
            "Bạn có thể hỏi:\n"
            "- Tháng này thế nào?\n"
            "- Phòng nào đang nợ tiền?\n"
            "- Hợp đồng nào sắp hết hạn?\n"
            "- Có bao nhiêu phòng trống?\n"
            "- Bảo trì còn tồn đọng không?\n\n"
            "Tôi cũng tự động gửi báo cáo lúc 20h và nhắc nợ lúc 9h sáng."
        )
    else:
        tenant = resolve_tenant(chat_id)
        name = tenant["name"].split()[-1] if tenant else "ban"
        msg = (
            f"Xin chào {name}! Tôi là trợ lý nhà trọ.\n\n"
            "Tôi có thể giúp bạn:\n"
            "- Kiểm tra công nợ, hóa đơn\n"
            "- Xem thông tin hợp đồng\n"
            "- Báo hỏng, yêu cầu sửa chữa\n"
            "- Xem trạng thái yêu cầu đã gửi"
        )
    await update.message.reply_text(msg)


async def handle_report(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Lệnh /report — admin gọi báo cáo thủ công bất cứ lúc nào."""
    chat_id = str(update.effective_chat.id)
    if chat_id not in ADMIN_CHAT_IDS:
        await update.message.reply_text("Lệnh này chỉ dành cho admin.")
        return
    await context.bot.send_chat_action(chat_id=chat_id, action="upload_photo")
    await task_daily_report(context.bot)


async def handle_alert(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Lệnh /alert — kiểm tra cảnh báo ngay lập tức."""
    chat_id = str(update.effective_chat.id)
    if chat_id not in ADMIN_CHAT_IDS:
        await update.message.reply_text("Lệnh này chỉ dành cho admin.")
        return
    await task_expiry_alert(context.bot)


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.effective_chat.id)
    text = (update.message.text or "").strip()
    if not text:
        return

    is_admin = chat_id in ADMIN_CHAT_IDS
    role = "admin" if is_admin else "tenant"
    logger.info(f"[{role}] {chat_id}: '{text[:60]}'")

    await context.bot.send_chat_action(chat_id=chat_id, action="typing")
    msg_history = get_history(chat_id)

    try:
        if is_admin:
            agent = get_admin_agent()
            result = await agent.run(text, message_history=msg_history)
        else:
            tenant = resolve_tenant(chat_id)
            if not tenant:
                await update.message.reply_text(
                    "Xin lỗi, mình chưa tìm thấy thông tin của bạn. "
                    "Vui lòng liên hệ chủ nhà để được hỗ trợ."
                )
                return
            agent = get_tenant_agent(tenant["id"])
            result = await agent.run(text, message_history=msg_history)

        reply = result.output
        save_history(chat_id, result.all_messages())

    except Exception as e:
        logger.error(f"Agent error: {e}", exc_info=True)
        reply = "Xin lỗi, hệ thống đang gặp sự cố. Vui lòng thử lại."

    await update.message.reply_text(reply)


async def handle_test_scheduler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Lệnh /test_scheduler — chạy thử tất cả scheduled tasks ngay lập tức."""
    chat_id = str(update.effective_chat.id)
    if chat_id not in ADMIN_CHAT_IDS:
        await update.message.reply_text("Lệnh này chỉ dành cho admin.")
        return
    await update.message.reply_text("Đang chạy thử tất cả scheduled tasks...")
    await task_debt_reminder(context.bot)
    await update.message.reply_text("✅ Debt reminder xong")
    await task_expiry_alert(context.bot)
    await update.message.reply_text("✅ Expiry alert xong")
    await task_daily_report(context.bot)
    await update.message.reply_text("✅ Daily report xong\n\nTất cả tasks đã chạy!")
    chat_id = str(update.effective_chat.id)
    _history.pop(chat_id, None)
    await update.message.reply_text("Đã xóa lịch sử. Bắt đầu lại nhé!")


# ── Main ──────────────────────────────────────────────────────────

async def main():
    if not GROQ_API_KEY:
        print("Thieu GROQ_API_KEY trong .env")
        return
    if not TELEGRAM_TOKEN:
        print("Thieu TELEGRAM_BOT_TOKEN trong .env")
        return

    print("AI Agent dang khoi dong...")
    print(f"Admin IDs : {ADMIN_CHAT_IDS or '(chua set)'}")
    print(f"Tenants   : {[t['name'] for t in db.TENANTS.values()]}")
    print("Lenh bot  : /start /clear /report /alert")
    print("Scheduler : Nhac no 9h | Canh bao 10h | Bao cao 20h")
    print("Nhan /start tren Telegram de bat dau!\n")

    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start",  handle_start))
    app.add_handler(CommandHandler("clear",  handle_clear))
    app.add_handler(CommandHandler("report", handle_report))
    app.add_handler(CommandHandler("alert",  handle_alert))
    app.add_handler(CommandHandler("test_scheduler", handle_test_scheduler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    async with app:
        await app.start()
        await app.updater.start_polling(allowed_updates=["message"])
        # Chạy scheduler song song
        await run_scheduler(app.bot)


if __name__ == "__main__":
    asyncio.run(main())