"""
Модуль 2: Симулятор накоплений и сравнение стратегий.
Запуск: python savings_simulator.py
"""

import math
from mortgage_core import MortgageCalculator

class SavingsSimulator:
    """
    Симулятор роста накоплений на вкладе с ежемесячным пополнением.
    """
    def __init__(self, initial_amount: float = 0.0, monthly_deposit: float = 0.0):
        self.initial_amount = initial_amount
        self.monthly_deposit = monthly_deposit
        self.history = []

    def simulate(self, annual_rate: float, months: int):
        """
        Моделирует накопление с фиксированной годовой ставкой.
        annual_rate: годовая ставка в процентах (например, 14.0)
        months: количество месяцев
        """
        monthly_rate = annual_rate / 100 / 12
        balance = self.initial_amount
        total_deposited = self.initial_amount
        self.history = []

        for month in range(1, months + 1):
            # Вносим пополнение в начале месяца
            balance += self.monthly_deposit
            total_deposited += self.monthly_deposit
            
            # Начисляем проценты в конце месяца
            interest = balance * monthly_rate
            balance += interest
            
            self.history.append({
                'month': month,
                'deposited': total_deposited,
                'interest': interest,
                'balance': balance
            })

        return {
            'final_balance': balance,
            'total_deposited': total_deposited,
            'total_interest': balance - total_deposited,
            'history': self.history
        }

    def simulate_variable_rates(self, rate_schedule: list, months: int):
        """
        Моделирует накопление с переменными ставками.
        rate_schedule: список кортежей (начальный_месяц, конечный_месяц, ставка)
        Пример: [(1, 3, 19.0), (4, 6, 15.5), (7, 12, 14.0)]
        """
        balance = self.initial_amount
        total_deposited = self.initial_amount
        self.history = []

        for month in range(1, months + 1):
            # Определяем ставку для текущего месяца
            current_rate = None
            for start_month, end_month, rate in rate_schedule:
                if start_month <= month <= end_month:
                    current_rate = rate
                    break
            
            if current_rate is None:
                # Если ставка не задана, используем последнюю известную или 12%
                current_rate = rate_schedule[-1][2] if rate_schedule else 12.0

            monthly_rate = current_rate / 100 / 12
            
            # Вносим пополнение
            balance += self.monthly_deposit
            total_deposited += self.monthly_deposit
            
            # Начисляем проценты
            interest = balance * monthly_rate
            balance += interest
            
            self.history.append({
                'month': month,
                'rate': current_rate,
                'deposited': total_deposited,
                'interest': interest,
                'balance': balance
            })

        return {
            'final_balance': balance,
            'total_deposited': total_deposited,
            'total_interest': balance - total_deposited,
            'history': self.history
        }


def compare_strategies(mortgage_result: dict, extra_payment: float, deposit_rate: float):
    """
    Сравнивает стратегию досрочного погашения и накопления на вкладе.
    """
    months = mortgage_result['new_term_months']
    simulator = SavingsSimulator(monthly_deposit=extra_payment)
    
    # Симуляция накопления
    savings_result = simulator.simulate(deposit_rate, months)
    
    # Экономия от досрочного погашения
    mortgage_savings = mortgage_result['interest_saved']
    
    # Сравнение
    final_savings = savings_result['final_balance']
    difference = final_savings - mortgage_savings
    
    return {
        'months': months,
        'extra_payment': extra_payment,
        'deposit_rate': deposit_rate,
        'mortgage_savings': mortgage_savings,
        'savings_final_balance': final_savings,
        'savings_total_interest': savings_result['total_interest'],
        'difference': difference,
        'recommendation': 'НАКОПЛЕНИЕ' if difference > 0 else 'ДОСРОЧНОЕ ПОГАШЕНИЕ'
    }


def print_comparison(comparison: dict):
    """Красиво выводит результаты сравнения."""
    print("\n" + "=" * 70)
    print("СРАВНЕНИЕ СТРАТЕГИЙ: НАКОПЛЕНИЕ vs ДОСРОЧНОЕ ПОГАШЕНИЕ")
    print("=" * 70)
    print(f"Период анализа: {comparison['months']} мес. ({comparison['months']/12:.1f} лет)")
    print(f"Ежемесячный дополнительный взнос: {comparison['extra_payment']:,.2f} ₽")
    
    # Обработка ставки (может быть числом или строкой)
    rate = comparison['deposit_rate']
    if isinstance(rate, (int, float)):
        print(f"Ставка по вкладу: {rate:.1f}% годовых")
    else:
        print(f"Ставка по вкладу: {rate}")
    
    print("-" * 70)
    
    print("\n📊 СТРАТЕГИЯ 1: ДОСРОЧНОЕ ПОГАШЕНИЕ ИПОТЕКИ")
    print(f"   Экономия на процентах: {comparison['mortgage_savings']:,.2f} ₽")
    
    print("\n📊 СТРАТЕГИЯ 2: НАКОПЛЕНИЕ НА ВКЛАДЕ")
    print(f"   Итоговая сумма на счёте: {comparison['savings_final_balance']:,.2f} ₽")
    print(f"   Из них начислено процентов: {comparison['savings_total_interest']:,.2f} ₽")
    
    print("\n" + "-" * 70)
    print("💰 РЕЗУЛЬТАТ СРАВНЕНИЯ:")
    
    difference = comparison['difference']
    if difference > 0:
        print(f"   ✅ НАКОПЛЕНИЕ ВЫГОДНЕЕ на {difference:,.2f} ₽")
    elif difference < 0:
        print(f"   ❌ ДОСРОЧНОЕ ПОГАШЕНИЕ ВЫГОДНЕЕ на {-difference:,.2f} ₽")
    else:
        print(f"   ⚪ Стратегии равноценны")
    
    print(f"\n📋 РЕКОМЕНДАЦИЯ: {comparison['recommendation']}")
    print("=" * 70 + "\n")


def print_savings_table(history: list, limit: int = 12):
    """Выводит таблицу накоплений по месяцам (первые limit месяцев)."""
    print("\n📈 ДЕТАЛЬНАЯ ТАБЛИЦА НАКОПЛЕНИЙ (первые 12 месяцев):")
    print("-" * 65)
    print(f"{'Месяц':<6} {'Ставка %':<10} {'Внесено':<15} {'Проценты':<15} {'Баланс':<15}")
    print("-" * 65)
    
    for record in history[:limit]:
        rate_val = record.get('rate')
        if rate_val is not None:
            rate_str = f"{rate_val:.1f}"
        else:
            rate_str = "—"
        print(f"{record['month']:<6} {rate_str:<10} {record['deposited']:>13,.2f} ₽  "
              f"{record['interest']:>13,.2f} ₽  {record['balance']:>13,.2f} ₽")
    print("-" * 65)


# --- ЗАПУСК ПРОГРАММЫ ---
if __name__ == "__main__":
    # Ваши данные
    PRINCIPAL = 5243334.86
    ANNUAL_RATE = 1.5
    REMAINING_YEARS = 16
    REMAINING_MONTHS = 2
    EXTRA_PAYMENT = 80000 - 30315.74  # ~49684.26 ₽

    # Создаём ипотечный калькулятор и получаем результат досрочного погашения
    calc = MortgageCalculator(PRINCIPAL, ANNUAL_RATE, REMAINING_YEARS, REMAINING_MONTHS)
    mortgage_result = calc.calculate_early_repayment(EXTRA_PAYMENT)

    if not mortgage_result:
        print("Ошибка в расчёте ипотеки.")
        exit()

    print("\n" + "=" * 70)
    print("АНАЛИЗ ФИНАНСОВОЙ СТРАТЕГИИ")
    print("=" * 70)
    print(f"Дополнительный ежемесячный взнос: {EXTRA_PAYMENT:,.2f} ₽")
    print(f"Срок погашения при досрочке: {mortgage_result['new_term_months']} месяцев")
    print("=" * 70)

    # --- СЦЕНАРИЙ 1: Консервативный (ставка 12%) ---
    print("\n🔵 СЦЕНАРИЙ 1: КОНСЕРВАТИВНЫЙ (ставка по вкладу 12%)")
    comparison_12 = compare_strategies(mortgage_result, EXTRA_PAYMENT, 12.0)
    print_comparison(comparison_12)

    # --- СЦЕНАРИЙ 2: Оптимистичный (ставка 14%) ---
    print("\n🟢 СЦЕНАРИЙ 2: ОПТИМИСТИЧНЫЙ (ставка по вкладу 14%)")
    comparison_14 = compare_strategies(mortgage_result, EXTRA_PAYMENT, 14.0)
    print_comparison(comparison_14)

    # --- СЦЕНАРИЙ 3: С переменными ставками (имитация стратегии с ВТБ и Газпромбанком) ---
    print("\n🟡 СЦЕНАРИЙ 3: ПЕРЕМЕННЫЕ СТАВКИ (стратегия с приветственными ставками)")
    
    # График ставок: (начало, конец, ставка)
    rate_schedule = [
        (1, 3, 19.0),    # ВТБ приветственная на 3 месяца
        (4, 6, 15.5),    # Газпромбанк вклад на 3 месяца
        (7, 12, 14.5),   # Альфа-Банк вклад на 6 месяцев
        (13, 69, 12.0)   # Остальное время — консервативная ставка
    ]
    
    simulator = SavingsSimulator(monthly_deposit=EXTRA_PAYMENT)
    variable_result = simulator.simulate_variable_rates(rate_schedule, mortgage_result['new_term_months'])
    
    mortgage_savings = mortgage_result['interest_saved']
    final_savings = variable_result['final_balance']
    difference = final_savings - mortgage_savings
    
    comparison_variable = {
        'months': mortgage_result['new_term_months'],
        'extra_payment': EXTRA_PAYMENT,
        'deposit_rate': "переменная",
        'mortgage_savings': mortgage_savings,
        'savings_final_balance': final_savings,
        'savings_total_interest': variable_result['total_interest'],
        'difference': difference,
        'recommendation': 'НАКОПЛЕНИЕ' if difference > 0 else 'ДОСРОЧНОЕ ПОГАШЕНИЕ'
    }
    
    print_comparison(comparison_variable)
    print_savings_table(variable_result['history'], limit=12)

    # --- ИТОГОВЫЙ ВЫВОД ---
    print("\n" + "=" * 70)
    print("ОБЩИЙ ВЫВОД")
    print("=" * 70)
    
    if comparison_12['difference'] > 0 and comparison_14['difference'] > 0 and comparison_variable['difference'] > 0:
        print("✅ При любом разумном сценарии НАКОПЛЕНИЕ НА ВКЛАДЕ ВЫГОДНЕЕ,")
        print("   чем досрочное погашение ипотеки под 1.5%.")
        print("\n   Рекомендуется:")
        print("   1. Открыть накопительный счёт с высокой приветственной ставкой.")
        print("   2. Ежемесячно откладывать ~50 000 ₽.")
        print("   3. Раз в 3-6 месяцев перекладывать накопленное на срочный вклад.")
    else:
        print("⚠️ Результат зависит от рыночных ставок. Требуется дополнительный анализ.")
    
    print("=" * 70 + "\n")