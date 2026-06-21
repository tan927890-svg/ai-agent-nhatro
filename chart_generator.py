"""
chart_generator_v2.py — Template ảnh báo cáo nhà trọ đẹp, chuẩn mobile.

3 template cố định:
  1. chart_revenue()   — Doanh thu tháng
  2. chart_debt()      — Bảng công nợ
  3. chart_occupancy() — Tỷ lệ lấp đầy

Mỗi lần /report chỉ cần gọi generate_report_charts() → list BytesIO.
"""

import io
import datetime
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch
import matplotlib.gridspec as gridspec
import numpy as np
import mock_data as db

# ─── DESIGN TOKENS ────────────────────────────────────────────────
BG          = "#F0F4FF"        # nền xanh nhạt dễ nhìn
CARD_BG     = "#FFFFFF"
HEADER_BG   = "#1E3A5F"       # xanh navy đậm
HEADER_FG   = "#FFFFFF"
ACCENT      = "#2563EB"       # xanh lam chính
GREEN       = "#16A34A"
RED         = "#DC2626"
ORANGE      = "#EA580C"
GRAY_LIGHT  = "#E2E8F0"
GRAY_MID    = "#94A3B8"
TEXT_DARK   = "#1E293B"
TEXT_LIGHT  = "#64748B"

FONT_TITLE  = {"fontsize": 13, "fontweight": "bold",  "color": TEXT_DARK}
FONT_SUB    = {"fontsize": 9,  "fontweight": "normal","color": TEXT_LIGHT}
FONT_VALUE  = {"fontsize": 15, "fontweight": "bold",  "color": TEXT_DARK}

APP_NAME    = "NHÀ TRỌ MANAGER"
TODAY       = datetime.datetime.now().strftime("%d/%m/%Y")
MONTH_LABEL = datetime.datetime.now().strftime("%m/%Y")

DPI = 150
W   = 9    # inch — vừa màn hình điện thoại khi zoom
H1  = 6.2  # chiều cao chart 1
H2  = 5.5  # chart 2
H3  = 5.8  # chart 3


def _buf(fig) -> io.BytesIO:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=DPI, bbox_inches="tight",
                facecolor=fig.get_facecolor())
    buf.seek(0)
    plt.close(fig)
    return buf


def _fmt_vnd(amount) -> str:
    """Format số tiền đầy đủ, có dấu chấm ngăn cách hàng nghìn, kèm đơn vị VNĐ."""
    return f"{amount:,.0f}".replace(",", ".") + " VNĐ"


def _draw_header(ax_header, title: str, subtitle: str):
    """Vẽ thanh header đậm trên cùng mỗi ảnh."""
    ax_header.set_facecolor(HEADER_BG)
    ax_header.set_xlim(0, 1)
    ax_header.set_ylim(0, 1)
    ax_header.axis("off")

    # Logo chấm tròn nhỏ — dùng marker scatter để luôn tròn đều,
    # không bị méo thành oval theo tỉ lệ trục như patches.Circle
    ax_header.scatter([0.045], [0.5], s=620, color=ACCENT,
                      transform=ax_header.transAxes, zorder=3,
                      clip_on=False)
    ax_header.text(0.045, 0.5, "N", color="white", fontsize=11, fontweight="bold",
                   ha="center", va="center", transform=ax_header.transAxes, zorder=4)

    # Tên app + ngày (đẩy sang phải để không chạm logo)
    ax_header.text(0.13, 0.72, APP_NAME, color="white", fontsize=8,
                   fontweight="bold", transform=ax_header.transAxes, alpha=0.7)
    ax_header.text(0.13, 0.28, f"Ngày {TODAY}", color="white", fontsize=7,
                   transform=ax_header.transAxes, alpha=0.5)

    # Tiêu đề chính (giữa)
    ax_header.text(0.5, 0.58, title, color="white", fontsize=14,
                   fontweight="bold", ha="center", transform=ax_header.transAxes)
    ax_header.text(0.5, 0.22, subtitle, color="#93C5FD", fontsize=8,
                   ha="center", transform=ax_header.transAxes)

    # Tag góc phải
    ax_header.text(0.97, 0.5, f"Tháng {MONTH_LABEL}", color="#BAE6FD",
                   fontsize=8, fontweight="bold", ha="right", va="center",
                   transform=ax_header.transAxes)


def _stat_card(ax, x, y, w, h, label, value, value_color=TEXT_DARK, unit=""):
    """Vẽ một thẻ KPI nhỏ trong axes."""
    box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.01",
                         facecolor=CARD_BG, edgecolor=GRAY_LIGHT, linewidth=1.2,
                         transform=ax.transAxes, zorder=2)
    ax.add_patch(box)
    ax.text(x + w/2, y + h*0.72, value + unit, color=value_color,
            fontsize=11, fontweight="bold", ha="center", va="center",
            transform=ax.transAxes, zorder=3)
    ax.text(x + w/2, y + h*0.25, label, color=TEXT_LIGHT,
            fontsize=7.5, ha="center", va="center",
            transform=ax.transAxes, zorder=3)


# ══════════════════════════════════════════════════════════════════
# CHART 1 — DOANH THU
# ══════════════════════════════════════════════════════════════════

def chart_revenue() -> io.BytesIO:
    now = datetime.datetime.now()
    month, year = now.month, now.year

    # Tính dữ liệu
    all_inv = [i for invs in db.INVOICES.values() for i in invs
               if i["month"] == month and i["year"] == year]
    paid_total   = sum(i["total"] for i in all_inv if i["status"] == "paid")
    unpaid_total = sum(i["total"] for i in all_inv if i["status"] == "unpaid")
    grand_total  = paid_total + unpaid_total
    rate         = paid_total / grand_total * 100 if grand_total else 0

    names, paid_list, unpaid_list, paid_raw, unpaid_raw = [], [], [], [], []
    for tid, tenant in db.TENANTS.items():
        invs = [i for i in db.INVOICES.get(tid, [])
                if i["month"] == month and i["year"] == year]
        if not invs:
            continue
        p_raw = sum(i["total"] for i in invs if i["status"] == "paid")
        u_raw = sum(i["total"] for i in invs if i["status"] == "unpaid")
        names.append(f"{tenant['name'].split()[-1]}\n(P.{tenant['room']})")
        paid_list.append(p_raw / 1_000_000)
        unpaid_list.append(u_raw / 1_000_000)
        paid_raw.append(p_raw)
        unpaid_raw.append(u_raw)

    # Layout
    fig = plt.figure(figsize=(W, H1), facecolor=BG)
    gs = gridspec.GridSpec(3, 1, figure=fig, height_ratios=[0.18, 0.55, 0.27],
                           hspace=0.12)

    # Header
    ax_h = fig.add_subplot(gs[0])
    _draw_header(ax_h, "BÁO CÁO DOANH THU", f"Tháng {month}/{year} - Tổng kết thu chi")

    # Bar chart
    ax = fig.add_subplot(gs[1])
    ax.set_facecolor(CARD_BG)
    for spine in ax.spines.values():
        spine.set_edgecolor(GRAY_LIGHT)

    x   = np.arange(len(names))
    w   = 0.5
    b1  = ax.bar(x, paid_list,   width=w, color=GREEN,  label="Đã thu",   zorder=3, linewidth=0)
    b2  = ax.bar(x, unpaid_list, width=w, bottom=paid_list, color=RED,    label="Chưa thu", zorder=3, linewidth=0)

    # Label trên mỗi bar
    for bar, val, raw in zip(b1, paid_list, paid_raw):
        if val > 0:
            ax.text(bar.get_x() + bar.get_width()/2, val/2,
                    _fmt_vnd(raw), ha="center", va="center", fontsize=7.5,
                    color="white", fontweight="bold", rotation=0)
    for bar, base, val, raw in zip(b2, paid_list, unpaid_list, unpaid_raw):
        if val > 0:
            ax.text(bar.get_x() + bar.get_width()/2, base + val/2,
                    _fmt_vnd(raw), ha="center", va="center", fontsize=7.5,
                    color="white", fontweight="bold", rotation=0)

    ax.set_xticks(x)
    ax.set_xticklabels(names, fontsize=9, color=TEXT_DARK)
    ax.set_ylabel("Triệu đồng (quy đổi trục)", fontsize=8, color=TEXT_LIGHT)
    ax.yaxis.grid(True, linestyle="--", alpha=0.35, color=GRAY_MID, zorder=0)
    ax.set_axisbelow(True)
    ax.tick_params(colors=TEXT_LIGHT, labelsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(fontsize=9, framealpha=0.9, loc="upper right",
              facecolor=CARD_BG, edgecolor=GRAY_LIGHT)
    totals = [p + u for p, u in zip(paid_list, unpaid_list)]
    ax.set_ylim(0, max(totals) * 1.25 + 0.3)

    # Footer KPI bar
    ax_f = fig.add_subplot(gs[2])
    ax_f.set_facecolor(BG)
    ax_f.axis("off")
    ax_f.set_xlim(0, 1); ax_f.set_ylim(0, 1)

    # Progress bar tỷ lệ thu
    bar_x, bar_y, bar_w, bar_h = 0.05, 0.55, 0.90, 0.18
    ax_f.add_patch(FancyBboxPatch((bar_x, bar_y), bar_w, bar_h,
                                  boxstyle="round,pad=0.005",
                                  facecolor=GRAY_LIGHT, edgecolor="none",
                                  transform=ax_f.transAxes, zorder=2))
    fill = bar_w * (rate / 100)
    ax_f.add_patch(FancyBboxPatch((bar_x, bar_y), fill, bar_h,
                                  boxstyle="round,pad=0.005",
                                  facecolor=GREEN if rate >= 70 else ORANGE,
                                  edgecolor="none",
                                  transform=ax_f.transAxes, zorder=3))
    ax_f.text(bar_x + bar_w/2, bar_y + bar_h/2, f"Tỷ lệ thu: {rate:.0f}%",
              color="white", fontsize=9, fontweight="bold",
              ha="center", va="center", transform=ax_f.transAxes, zorder=4)

    # 3 stat cards
    _stat_card(ax_f, 0.03, 0.02, 0.29, 0.45,
               "Tổng phát sinh", _fmt_vnd(grand_total), ACCENT)
    _stat_card(ax_f, 0.36, 0.02, 0.29, 0.45,
               "Đã thu được", _fmt_vnd(paid_total), GREEN)
    _stat_card(ax_f, 0.69, 0.02, 0.29, 0.45,
               "Còn chưa thu", _fmt_vnd(unpaid_total), RED)

    fig.tight_layout(pad=0.4)
    return _buf(fig)


# ══════════════════════════════════════════════════════════════════
# CHART 2 — BANG CONG NO
# ══════════════════════════════════════════════════════════════════

def chart_debt() -> io.BytesIO:
    # Lấy danh sách nợ
    debtors = []
    total_debt = 0
    for tid, tenant in db.TENANTS.items():
        unpaid = [i for i in db.INVOICES.get(tid, []) if i["status"] == "unpaid"]
        if not unpaid:
            continue
        total = sum(i["total"] for i in unpaid)
        total_debt += total
        months = ", ".join(f"T{i['month']}" for i in unpaid)
        due = unpaid[0]["due_date"]
        days_overdue = 11  # mock — trong thực tế tính từ due_date
        debtors.append({
            "name": tenant["name"],
            "room": tenant["room"],
            "months": months,
            "total": total,
            "due": due,
            "overdue": days_overdue,
        })

    n_rows = max(len(debtors), 1)
    fig_h  = max(H2, 2.8 + n_rows * 0.72)
    fig    = plt.figure(figsize=(W, fig_h), facecolor=BG)
    gs     = gridspec.GridSpec(3, 1, figure=fig,
                               height_ratios=[0.16, 0.62, 0.22], hspace=0.10)

    # Header
    ax_h = fig.add_subplot(gs[0])
    _draw_header(ax_h, "BẢNG CÔNG NỢ", "Danh sách chưa thanh toán - Cần xử lý ngay")

    # Bảng
    ax = fig.add_subplot(gs[1])
    ax.set_facecolor(BG)
    ax.axis("off")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)

    if not debtors:
        ax.text(0.5, 0.5, "Không có ai đang nợ tiền!\nTất cả đã thanh toán đầy đủ.",
                ha="center", va="center", fontsize=12, color=GREEN,
                fontweight="bold", transform=ax.transAxes)
    else:
        cols = ["Tên tenant", "Phòng", "Tháng nợ", "Số tiền", "Hạn cuối"]
        col_xs = [0.01, 0.30, 0.41, 0.55, 0.85]
        col_ws = [0.28, 0.10, 0.13, 0.29, 0.15]

        # Header row
        row_h = min(0.13, 0.85 / (n_rows + 1))
        hdr_y = 1.0 - row_h
        hdr_box = FancyBboxPatch((0, hdr_y), 1.0, row_h,
                                  boxstyle="round,pad=0.005",
                                  facecolor=HEADER_BG, edgecolor="none",
                                  transform=ax.transAxes, zorder=2)
        ax.add_patch(hdr_box)
        for col, cx in zip(cols, col_xs):
            ax.text(cx + 0.01, hdr_y + row_h * 0.5, col, color="white",
                    fontsize=8, fontweight="bold", va="center",
                    transform=ax.transAxes, zorder=3)

        # Data rows
        for i, d in enumerate(debtors):
            ry = hdr_y - (i + 1) * row_h
            row_color = "#FFF1F1" if i % 2 == 0 else CARD_BG
            ax.add_patch(FancyBboxPatch((0, ry), 1.0, row_h,
                                        boxstyle="round,pad=0.003",
                                        facecolor=row_color, edgecolor=GRAY_LIGHT,
                                        linewidth=0.8, transform=ax.transAxes, zorder=2))

            vals = [d["name"], f"P.{d['room']}", d["months"],
                    _fmt_vnd(d["total"]), d["due"]]
            val_colors = [TEXT_DARK, ACCENT, ORANGE, RED, TEXT_DARK]
            for val, cx, vc in zip(vals, col_xs, val_colors):
                ax.text(cx + 0.01, ry + row_h * 0.5, str(val), color=vc,
                        fontsize=8.5, va="center", transform=ax.transAxes, zorder=3)

    # Footer tổng
    ax_f = fig.add_subplot(gs[2])
    ax_f.set_facecolor(BG)
    ax_f.axis("off")
    ax_f.set_xlim(0, 1); ax_f.set_ylim(0, 1)

    _stat_card(ax_f, 0.03, 0.08, 0.29, 0.82,
               "Số người đang nợ", str(len(debtors)), RED)
    _stat_card(ax_f, 0.36, 0.08, 0.29, 0.82,
               "Tổng công nợ", _fmt_vnd(total_debt), RED)
    _stat_card(ax_f, 0.69, 0.08, 0.29, 0.82,
               "Mức độ", "CAO" if total_debt > 5_000_000 else "TB",
               RED if total_debt > 5_000_000 else ORANGE)

    fig.tight_layout(pad=0.4)
    return _buf(fig)


# ══════════════════════════════════════════════════════════════════
# CHART 3 — TY LE LAP DAY
# ══════════════════════════════════════════════════════════════════

def chart_occupancy() -> io.BytesIO:
    rooms       = list(db.ROOMS.values())
    n_total     = len(rooms)
    occupied    = [r for r in rooms if r["status"] == "occupied"]
    vacant      = [r for r in rooms if r["status"] == "vacant"]
    maintenance = [r for r in rooms if r["status"] == "maintenance"]
    rate        = len(occupied) / n_total * 100 if n_total else 0

    fig = plt.figure(figsize=(W, H3), facecolor=BG)
    gs  = gridspec.GridSpec(3, 2, figure=fig,
                            height_ratios=[0.18, 0.55, 0.27],
                            width_ratios=[0.52, 0.48],
                            hspace=0.12, wspace=0.08)

    # Header (span 2 cột)
    ax_h = fig.add_subplot(gs[0, :])
    _draw_header(ax_h, "TỶ LỆ LẤP ĐẦY PHÒNG", f"Tổng {n_total} phòng | Cập nhật {TODAY}")

    # Donut chart bên trái
    ax_pie = fig.add_subplot(gs[1, 0])
    ax_pie.set_facecolor(CARD_BG)
    for spine in ax_pie.spines.values():
        spine.set_edgecolor(GRAY_LIGHT)

    sizes  = [len(occupied), len(vacant), len(maintenance)]
    colors = [GREEN, ORANGE, GRAY_MID]
    labels = ["Đang thuê", "Còn trống", "Bảo trì"]
    # Lọc bỏ zero
    nonzero = [(s, c, l) for s, c, l in zip(sizes, colors, labels) if s > 0]
    sizes_nz, colors_nz, labels_nz = zip(*nonzero) if nonzero else ([1], [GRAY_MID], ["Khong co"])

    wedges, texts, autotexts = ax_pie.pie(
        sizes_nz, colors=colors_nz, labels=None,
        autopct="%1.0f%%", startangle=90, pctdistance=0.72,
        wedgeprops={"edgecolor": "white", "linewidth": 2.5, "width": 0.55},
    )
    for at in autotexts:
        at.set_fontsize(9); at.set_fontweight("bold"); at.set_color("white")

    # Số to ở giữa donut
    ax_pie.text(0, 0, f"{rate:.0f}%", ha="center", va="center",
                fontsize=20, fontweight="bold", color=TEXT_DARK)
    ax_pie.text(0, -0.22, "lấp đầy", ha="center", va="center",
                fontsize=8, color=TEXT_LIGHT)

    # Bảng tóm tắt bên phải
    ax_info = fig.add_subplot(gs[1, 1])
    ax_info.set_facecolor(CARD_BG)
    ax_info.axis("off")
    ax_info.set_xlim(0, 1); ax_info.set_ylim(0, 1)

    # Legend items
    items = [
        (GREEN,    "Đang thuê",   len(occupied),    "phòng"),
        (ORANGE,   "Còn trống",   len(vacant),      "phòng"),
        (GRAY_MID, "Bảo trì",     len(maintenance), "phòng"),
    ]
    for k, (color, label, count, unit) in enumerate(items):
        y = 0.86 - k * 0.27
        # Dot màu
        dot = plt.Circle((0.08, y + 0.04), 0.045, color=color,
                         transform=ax_info.transAxes, zorder=3)
        ax_info.add_patch(dot)
        ax_info.text(0.18, y + 0.07, label, color=TEXT_LIGHT,
                     fontsize=9, transform=ax_info.transAxes)
        ax_info.text(0.18, y - 0.06, f"{count} {unit}", color=color,
                     fontsize=14, fontweight="bold", transform=ax_info.transAxes)

    # Danh sách phòng trống
    if vacant:
        vnums = ", ".join(r["number"] for r in vacant)
        ax_info.text(0.08, 0.05, f"Phòng trống: {vnums}", color=ORANGE,
                     fontsize=8.5, fontweight="bold", transform=ax_info.transAxes)

    # Footer KPI
    ax_f = fig.add_subplot(gs[2, :])
    ax_f.set_facecolor(BG)
    ax_f.axis("off")
    ax_f.set_xlim(0, 1); ax_f.set_ylim(0, 1)

    rev_potential = sum(r["monthly_rent"] for r in occupied)
    rev_miss      = sum(r["monthly_rent"] for r in vacant)

    _stat_card(ax_f, 0.03,  0.08, 0.29, 0.82, "Tổng số phòng",    str(n_total),    ACCENT)
    _stat_card(ax_f, 0.36,  0.08, 0.29, 0.82, "Thu được / tháng", _fmt_vnd(rev_potential), GREEN)
    _stat_card(ax_f, 0.69,  0.08, 0.29, 0.82, "Bỏ lỡ / tháng",    _fmt_vnd(rev_miss),      RED if rev_miss > 0 else GREEN)

    fig.tight_layout(pad=0.4)
    return _buf(fig)


# ─── Entry point ──────────────────────────────────────────────────

def generate_report_charts() -> list[tuple[str, io.BytesIO]]:
    """Trả về [(caption, BytesIO), ...] — gọi trong handle_report và task_daily_report."""
    month = datetime.datetime.now().strftime("%m/%Y")
    return [
        (f"Bao cao doanh thu thang {month}", chart_revenue()),
        ("Bang cong no can xu ly",            chart_debt()),
        ("Ty le lap day phong hom nay",       chart_occupancy()),
    ]