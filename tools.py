"""
Tools của agent — dùng mock_data thay vì DB thật.
"""
import mock_data as db


async def get_my_debt(tenant_id: str) -> str:
    """Lấy công nợ hiện tại của người thuê."""
    try:
        invoices = db.INVOICES.get(tenant_id, [])
        unpaid = [inv for inv in invoices if inv["status"] == "unpaid"]
        if not unpaid:
            return "Bạn không có khoản nợ nào. Đã thanh toán đầy đủ!"
        total = sum(inv["total"] for inv in unpaid)
        lines = [f"Tổng nợ: {total:,.0f}đ"]
        for inv in unpaid:
            lines.append(f"- Tháng {inv['month']}/{inv['year']}: {inv['total']:,.0f}đ (hạn {inv['due_date']})")
        return "\n".join(lines)
    except Exception as e:
        return f"Lỗi: {e}"


async def get_invoice(tenant_id: str, month: int, year: int) -> str:
    """Lấy chi tiết hóa đơn theo tháng và năm."""
    try:
        invoices = db.INVOICES.get(tenant_id, [])
        inv = next((i for i in invoices if i["month"] == month and i["year"] == year), None)
        if not inv:
            return f"Không có hóa đơn tháng {month}/{year}"
        return (
            f"Hóa đơn tháng {month}/{year}:\n"
            f"- Tiền phòng: {inv['room_rent']:,.0f}đ\n"
            f"- Điện: {inv['electricity']:,.0f}đ\n"
            f"- Nước: {inv['water']:,.0f}đ\n"
            f"- Dịch vụ: {inv['service_fee']:,.0f}đ\n"
            f"- Tổng: {inv['total']:,.0f}đ\n"
            f"- Trạng thái: {'Đã đóng' if inv['status'] == 'paid' else 'Chưa đóng'}\n"
            f"- Hạn: {inv['due_date']}"
        )
    except Exception as e:
        return f"Lỗi: {e}"


async def get_my_contract(tenant_id: str) -> str:
    """Lấy thông tin hợp đồng thuê phòng hiện tại."""
    try:
        contract = db.CONTRACTS.get(tenant_id)
        if not contract:
            return "Không tìm thấy hợp đồng"
        tenant = db.TENANTS.get(tenant_id, {})
        return (
            f"Hợp đồng phòng {tenant.get('room')}:\n"
            f"- Bắt đầu: {contract['start_date']}\n"
            f"- Hết hạn: {contract['end_date']}\n"
            f"- Còn lại: {contract['days_left']} ngày\n"
            f"- Giá thuê: {contract['monthly_rent']:,.0f}đ/tháng\n"
            f"- Tiền cọc: {contract['deposit']:,.0f}đ"
        )
    except Exception as e:
        return f"Lỗi: {e}"


async def report_issue(tenant_id: str, title: str, description: str, priority: str = "medium") -> str:
    """Báo hỏng hoặc yêu cầu sửa chữa. priority là low, medium hoặc high."""
    try:
        ticket = db.add_maintenance(tenant_id, title, description, priority)
        return f"Đã ghi nhận yêu cầu #{ticket['id']}: {title}. Kỹ thuật viên sẽ liên hệ sớm nhất."
    except Exception as e:
        return f"Lỗi: {e}"


async def get_my_issues(tenant_id: str) -> str:
    """Xem các yêu cầu sửa chữa đã gửi."""
    try:
        tickets = [t for t in db.MAINTENANCE if t["tenant_id"] == tenant_id]
        if not tickets:
            return "Bạn chưa có yêu cầu sửa chữa nào."
        lines = [f"Có {len(tickets)} yêu cầu:"]
        for t in tickets:
            lines.append(f"- #{t['id']} {t['title']} [{t['status']}] - {t['created_at']}")
        return "\n".join(lines)
    except Exception as e:
        return f"Lỗi: {e}"


async def get_revenue_summary() -> str:
    """Tổng hợp doanh thu tháng hiện tại."""
    try:
        all_inv = [inv for invs in db.INVOICES.values() for inv in invs if inv["month"] == 6 and inv["year"] == 2026]
        paid   = [i for i in all_inv if i["status"] == "paid"]
        unpaid = [i for i in all_inv if i["status"] == "unpaid"]
        rate   = f"{len(paid)/len(all_inv)*100:.0f}%" if all_inv else "0%"
        return (
            f"Doanh thu tháng 6/2026:\n"
            f"- Tổng phát sinh: {sum(i['total'] for i in all_inv):,.0f}đ\n"
            f"- Đã thu: {sum(i['total'] for i in paid):,.0f}đ\n"
            f"- Chưa thu: {sum(i['total'] for i in unpaid):,.0f}đ\n"
            f"- Tỷ lệ thu: {rate} ({len(paid)}/{len(all_inv)} hóa đơn)"
        )
    except Exception as e:
        return f"Lỗi: {e}"


async def get_debt_list() -> str:
    """Danh sách tenant đang nợ tiền."""
    try:
        lines = []
        total_all = 0
        for tenant_id, invoices in db.INVOICES.items():
            unpaid = [i for i in invoices if i["status"] == "unpaid"]
            if unpaid:
                tenant = db.TENANTS.get(tenant_id, {})
                total = sum(i["total"] for i in unpaid)
                total_all += total
                lines.append(f"- {tenant.get('name')} (P.{tenant.get('room')}): {total:,.0f}đ ({len(unpaid)} tháng)")
        if not lines:
            return "Không có ai đang nợ tiền."
        return f"Tổng nợ: {total_all:,.0f}đ\n" + "\n".join(lines)
    except Exception as e:
        return f"Lỗi: {e}"


async def get_occupancy() -> str:
    """Tỷ lệ lấp đầy phòng: đang thuê, trống, bảo trì."""
    try:
        rooms       = list(db.ROOMS.values())
        occupied    = [r for r in rooms if r["status"] == "occupied"]
        vacant      = [r for r in rooms if r["status"] == "vacant"]
        maintenance = [r for r in rooms if r["status"] == "maintenance"]
        rate        = f"{len(occupied)/len(rooms)*100:.0f}%"
        return (
            f"Tình trạng phòng ({len(rooms)} phòng):\n"
            f"- Đang thuê: {len(occupied)} phòng ({rate})\n"
            f"- Còn trống: {len(vacant)} phòng ({', '.join(r['number'] for r in vacant)})\n"
            f"- Đang bảo trì: {len(maintenance)} phòng"
        )
    except Exception as e:
        return f"Lỗi: {e}"


async def get_expiring_contracts(days: int = 30) -> str:
    """Hợp đồng sắp hết hạn trong N ngày tới."""
    try:
        lines = []
        for tenant_id, contract in db.CONTRACTS.items():
            if contract["days_left"] <= days:
                tenant = db.TENANTS.get(tenant_id, {})
                lines.append(f"- {tenant.get('name')} (P.{tenant.get('room')}): còn {contract['days_left']} ngày (hết {contract['end_date']})")
        if not lines:
            return f"Không có hợp đồng nào hết hạn trong {days} ngày tới."
        return f"Hợp đồng sắp hết hạn ({len(lines)} hợp đồng):\n" + "\n".join(lines)
    except Exception as e:
        return f"Lỗi: {e}"


async def get_pending_maintenance() -> str:
    """Yêu cầu sửa chữa đang chờ xử lý."""
    try:
        pending = [t for t in db.MAINTENANCE if t["status"] == "pending"]
        if not pending:
            return "Không có yêu cầu sửa chữa nào đang chờ."
        lines = [f"Có {len(pending)} yêu cầu đang chờ:"]
        for t in pending:
            lines.append(f"- P.{t['room']}: {t['title']} [{t['priority']}] - {t['created_at']}")
        return "\n".join(lines)
    except Exception as e:
        return f"Lỗi: {e}"


TENANT_TOOLS = [get_my_debt, get_invoice, get_my_contract, report_issue, get_my_issues]
ADMIN_TOOLS  = [get_revenue_summary, get_debt_list, get_occupancy, get_expiring_contracts, get_pending_maintenance]