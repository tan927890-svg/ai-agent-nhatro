"""
Data mẫu — giả lập database nhà trọ để test agent.
Không cần DB thật, không cần Laravel.
Chỉnh số liệu ở đây để test các tình huống khác nhau.
"""

ROOMS = {
    "101": {"number": "101", "status": "occupied", "tenant_id": "t1", "monthly_rent": 2_500_000},
    "102": {"number": "102", "status": "occupied", "tenant_id": "t2", "monthly_rent": 2_800_000},
    "103": {"number": "103", "status": "vacant",   "tenant_id": None, "monthly_rent": 2_500_000},
    "201": {"number": "201", "status": "occupied", "tenant_id": "t3", "monthly_rent": 3_000_000},
    "202": {"number": "202", "status": "maintenance", "tenant_id": None, "monthly_rent": 3_000_000},
}

TENANTS = {
    "t1": {
        "id": "t1", "name": "Nguyễn Văn An",
        "room": "101", "phone": "0901234567",
        "telegram_chat_id": "111111111",
    },
    "t2": {
        "id": "t2", "name": "Trần Thị Bình",
        "room": "102", "phone": "0912345678",
        "telegram_chat_id": "222222222",
    },
    "t3": {
        "id": "t3", "name": "Lê Văn Cường",
        "room": "201", "phone": "0923456789",
        "telegram_chat_id": "333333333",
    },
}

INVOICES = {
    "t1": [
        {
            "month": 6, "year": 2026,
            "room_rent": 2_500_000, "electricity": 180_000,
            "water": 60_000, "service_fee": 50_000,
            "total": 2_790_000, "status": "unpaid",
            "due_date": "10/06/2026",
        },
        {
            "month": 5, "year": 2026,
            "room_rent": 2_500_000, "electricity": 160_000,
            "water": 55_000, "service_fee": 50_000,
            "total": 2_765_000, "status": "paid",
            "due_date": "10/05/2026",
        },
    ],
    "t2": [
        {
            "month": 6, "year": 2026,
            "room_rent": 2_800_000, "electricity": 210_000,
            "water": 70_000, "service_fee": 50_000,
            "total": 3_130_000, "status": "paid",
            "due_date": "10/06/2026",
        },
    ],
    "t3": [
        {
            "month": 6, "year": 2026,
            "room_rent": 3_000_000, "electricity": 240_000,
            "water": 80_000, "service_fee": 50_000,
            "total": 3_370_000, "status": "unpaid",
            "due_date": "10/06/2026",
        },
        {
            "month": 5, "year": 2026,
            "room_rent": 3_000_000, "electricity": 220_000,
            "water": 75_000, "service_fee": 50_000,
            "total": 3_345_000, "status": "unpaid",
            "due_date": "10/05/2026",
        },
    ],
}

CONTRACTS = {
    "t1": {
        "start_date": "01/01/2026", "end_date": "31/12/2026",
        "monthly_rent": 2_500_000, "deposit": 5_000_000,
        "days_left": 194, "status": "active",
    },
    "t2": {
        "start_date": "01/03/2026", "end_date": "28/02/2027",
        "monthly_rent": 2_800_000, "deposit": 5_600_000,
        "days_left": 254, "status": "active",
    },
    "t3": {
        "start_date": "01/07/2025", "end_date": "30/06/2026",
        "monthly_rent": 3_000_000, "deposit": 6_000_000,
        "days_left": 10, "status": "active",   # ← sắp hết hạn!
    },
}

MAINTENANCE = [
    {
        "id": 1, "tenant_id": "t1", "room": "101",
        "title": "Máy lạnh không lạnh",
        "description": "Máy lạnh phòng 101 bật lên nhưng không ra hơi lạnh",
        "priority": "high", "status": "pending",
        "created_at": "18/06/2026",
    },
    {
        "id": 2, "tenant_id": "t3", "room": "201",
        "title": "Vòi nước bị rỉ",
        "description": "Vòi nước trong toilet bị rỉ nhỏ giọt",
        "priority": "medium", "status": "pending",
        "created_at": "19/06/2026",
    },
]

# Counter để tạo ID mới cho maintenance tickets
_next_ticket_id = 3


def add_maintenance(tenant_id: str, title: str, description: str, priority: str) -> dict:
    global _next_ticket_id
    room = TENANTS.get(tenant_id, {}).get("room", "?")
    ticket = {
        "id": _next_ticket_id,
        "tenant_id": tenant_id,
        "room": room,
        "title": title,
        "description": description,
        "priority": priority,
        "status": "pending",
        "created_at": "20/06/2026",
    }
    MAINTENANCE.append(ticket)
    _next_ticket_id += 1
    return ticket
