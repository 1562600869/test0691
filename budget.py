#!/usr/bin/env python3
import sys
import os
import json
from datetime import datetime

DATA_FILE = os.path.expanduser("~/.budget.json")

RED = "\033[31m"
RESET = "\033[0m"


def load_data():
    if not os.path.exists(DATA_FILE):
        return {"current_year": None, "years": {}}
    with open(DATA_FILE, "r") as f:
        return json.load(f)


def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def fmt_fen(fen):
    yuan = fen / 100
    sign = "-" if fen < 0 else ""
    return f"{sign}{abs(yuan):.2f}"


def get_year_data(data, year=None):
    if year is None:
        year = data.get("current_year")
    if year is None:
        print("请先设置年份: python budget.py set-year <年份>")
        sys.exit(1)
    year_str = str(year)
    if year_str not in data["years"]:
        data["years"][year_str] = {"budgets": {}, "spends": []}
    return year_str, data["years"][year_str]


def cmd_set_year(args):
    if len(args) != 1:
        print("用法: python budget.py set-year <年份>")
        sys.exit(1)
    year = int(args[0])
    data = load_data()
    data["current_year"] = year
    year_str = str(year)
    if year_str not in data["years"]:
        data["years"][year_str] = {"budgets": {}, "spends": []}
    save_data(data)
    print(f"已设置当年为 {year} 年")


def cmd_allocate(args):
    if len(args) != 2:
        print("用法: python budget.py allocate <类别> <预算(分)>")
        sys.exit(1)
    category = args[0]
    budget = int(args[1])
    if budget < 0:
        print("预算不能为负数")
        sys.exit(1)
    data = load_data()
    year_str, year_data = get_year_data(data)
    year_data["budgets"][category] = budget
    save_data(data)
    print(f"{year_str}年 [{category}] 年度预算: {fmt_fen(budget)} 元")


def cmd_spend(args):
    if len(args) < 2:
        print("用法: python budget.py spend <类别> <金额(分)> [备注]")
        sys.exit(1)
    category = args[0]
    amount = int(args[1])
    desc = args[2] if len(args) > 2 else ""
    if amount < 0:
        print("支出金额不能为负数")
        sys.exit(1)
    data = load_data()
    year_str, year_data = get_year_data(data)
    if category not in year_data["budgets"]:
        print(f"类别 [{category}] 尚未分配预算，请先执行 allocate 命令")
        sys.exit(1)
    spend = {
        "category": category,
        "amount": amount,
        "desc": desc,
        "date": datetime.now().strftime("%Y-%m-%d")
    }
    year_data["spends"].append(spend)
    save_data(data)
    print(f"记录支出: [{category}] {fmt_fen(amount)} 元 - {desc} ({spend['date']})")


def calc_spent_by_category(year_data):
    spent = {}
    for s in year_data["spends"]:
        cat = s["category"]
        spent[cat] = spent.get(cat, 0) + s["amount"]
    return spent


def calc_spent_this_month(year_data, year, month):
    spent = {}
    for s in year_data["spends"]:
        s_date = datetime.strptime(s["date"], "%Y-%m-%d")
        if s_date.year == year and s_date.month == month:
            cat = s["category"]
            spent[cat] = spent.get(cat, 0) + s["amount"]
    return spent


def cmd_status(args):
    data = load_data()
    year_str, year_data = get_year_data(data)
    year = int(year_str)
    budgets = year_data["budgets"]
    spent = calc_spent_by_category(year_data)
    all_cats = sorted(set(budgets.keys()) | set(spent.keys()))
    if not all_cats:
        print(f"{year}年还没有任何预算分配和支出记录")
        return
    total_budget = sum(budgets.values())
    total_spent = sum(spent.values())
    total_remain = total_budget - total_spent
    print(f"\n{year}年预算总览")
    print("-" * 80)
    print(f"{'类别':<12}{'预算':>12}{'已花':>12}{'剩余':>12}{'完成率':>10}")
    print("-" * 80)
    for cat in all_cats:
        s = spent.get(cat, 0)
        if cat not in budgets:
            line = f"{cat:<12}{'未设置':>12}{fmt_fen(s):>12}{'-':>12}{'-':>9}"
            line = f"{RED}{line}{RESET}"
        else:
            budget = budgets[cat]
            remain = budget - s
            rate = s / budget * 100 if budget > 0 else 0
            line = f"{cat:<12}{fmt_fen(budget):>12}{fmt_fen(s):>12}{fmt_fen(remain):>12}{rate:>9.1f}%"
            if remain < 0:
                line = f"{RED}{line}{RESET}"
        print(line)
    print("-" * 80)
    total_line = f"{'合计':<12}{fmt_fen(total_budget):>12}{fmt_fen(total_spent):>12}{fmt_fen(total_remain):>12}{total_spent/total_budget*100 if total_budget>0 else 0:>9.1f}%"
    if total_remain < 0:
        total_line = f"{RED}{total_line}{RESET}"
    print(total_line)
    print()


def cmd_monthly(args):
    data = load_data()
    year_str, year_data = get_year_data(data)
    year = int(year_str)
    now = datetime.now()
    current_month = now.month
    current_day = now.day
    days_in_month = 365 / 12
    month_progress = min(current_day / days_in_month, 1.0)
    budgets = year_data["budgets"]
    spent_this_month = calc_spent_this_month(year_data, year, current_month)
    spent_total = calc_spent_by_category(year_data)
    all_cats = sorted(set(budgets.keys()) | set(spent_this_month.keys()) | set(spent_total.keys()))
    if not all_cats:
        print(f"{year}年还没有任何预算分配和支出记录")
        return
    print(f"\n{year}年{current_month}月支出 (本月进度: {month_progress*100:.0f}%)")
    print("-" * 90)
    print(f"{'类别':<12}{'月均预算':>12}{'本月已花':>12}{'节奏线':>12}{'超/节':>12}{'全年进度':>10}")
    print("-" * 90)
    for cat in all_cats:
        month_spent = spent_this_month.get(cat, 0)
        total_spent_cat = spent_total.get(cat, 0)
        if cat not in budgets:
            line = f"{cat:<12}{'未设置':>12}{fmt_fen(month_spent):>12}{'-':>12}{'-':>12}{'-':>9}"
            line = f"{RED}{line}{RESET}"
        else:
            annual_budget = budgets[cat]
            monthly_budget = annual_budget / 12
            pace = monthly_budget * month_progress
            diff = month_spent - pace
            annual_rate = total_spent_cat / annual_budget * 100 if annual_budget > 0 else 0
            line = f"{cat:<12}{fmt_fen(int(monthly_budget)):>12}{fmt_fen(month_spent):>12}{fmt_fen(int(pace)):>12}{fmt_fen(int(diff)):>12}{annual_rate:>9.1f}%"
            if diff > 0:
                line = f"{RED}{line}{RESET}"
        print(line)
    print("-" * 90)
    if budgets:
        total_monthly = sum(budgets.values()) / 12
        total_month_spent = sum(spent_this_month.values())
        total_pace = total_monthly * month_progress
        total_diff = total_month_spent - total_pace
        total_rate = sum(spent_total.values()) / sum(budgets.values()) * 100
        total_line = f"{'合计':<12}{fmt_fen(int(total_monthly)):>12}{fmt_fen(total_month_spent):>12}{fmt_fen(int(total_pace)):>12}{fmt_fen(int(total_diff)):>12}{total_rate:>9.1f}%"
        if total_diff > 0:
            total_line = f"{RED}{total_line}{RESET}"
        print(total_line)
    print()


def main():
    if len(sys.argv) < 2:
        print("用法:")
        print("  python budget.py set-year <年份>")
        print("  python budget.py allocate <类别> <预算(分)>")
        print("  python budget.py spend <类别> <金额(分)> [备注]")
        print("  python budget.py status")
        print("  python budget.py monthly")
        sys.exit(1)
    cmd = sys.argv[1]
    args = sys.argv[2:]
    commands = {
        "set-year": cmd_set_year,
        "allocate": cmd_allocate,
        "spend": cmd_spend,
        "status": cmd_status,
        "monthly": cmd_monthly,
    }
    if cmd not in commands:
        print(f"未知命令: {cmd}")
        print("可用命令: set-year, allocate, spend, status, monthly")
        sys.exit(1)
    commands[cmd](args)


if __name__ == "__main__":
    main()
