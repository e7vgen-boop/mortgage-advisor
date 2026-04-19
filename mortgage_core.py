"""
Модуль 1: Ядро расчета ипотеки с досрочным погашением.
Запуск: python mortgage_core.py
"""

import math

class MortgageCalculator:
    """
    Калькулятор для расчета ипотеки с досрочным погашением.
    """
    def __init__(self, principal: float, annual_rate: float, years: int = 20, months: int = 0):
        self.principal = principal  # Остаток основного долга
        self.annual_rate = annual_rate / 100  # Годовая ставка в долях единицы
        self.monthly_rate = self.annual_rate / 12
        self.term_months = years * 12 + months  # Оставшийся срок в месяцах

        # Рассчитываем текущий ежемесячный платеж (аннуитет)
        self.current_payment = self._calculate_payment(self.principal, self.monthly_rate, self.term_months)

    def _calculate_payment(self, p: float, r: float, n: int) -> float:
        """Вспомогательный метод для расчета аннуитетного платежа."""
        if r == 0:
            return p / n
        return p * (r * (1 + r)**n) / ((1 + r)**n - 1)

    def calculate_early_repayment(self, extra_monthly_payment: float):
        """
        Рассчитывает новый срок и экономию при регулярном досрочном погашении.
        extra_monthly_payment: сумма, которую вы будете вносить дополнительно каждый месяц.
        """
        balance = self.principal
        month = 0
        total_interest = 0
        total_paid = 0
        new_monthly_payment = self.current_payment + extra_monthly_payment

        while balance > 0:
            # Проценты за текущий месяц
            interest = balance * self.monthly_rate
            # Часть платежа, идущая в основной долг
            principal_payment = min(new_monthly_payment - interest, balance)

            balance -= principal_payment
            total_interest += interest
            total_paid += interest + principal_payment
            month += 1

            # Защита от бесконечного цикла
            if month > 100 * 12:
                print("Ошибка: превышен лимит итераций (100 лет).")
                return None

        # Расчет исходной переплаты (без досрочного погашения)
        original_interest = self.current_payment * self.term_months - self.principal
        # Экономия
        savings = original_interest - total_interest

        return {
            'new_term_months': month,
            'new_term_years': month / 12,
            'total_interest_paid': total_interest,
            'total_paid': total_paid,
            'interest_saved': savings,
            'months_saved': self.term_months - month
        }

    def generate_payment_schedule(self, extra_payment: float = 0.0) -> list:
        """
        Генерирует детальный график платежей с учётом дополнительного ежемесячного взноса.
        
        Args:
            extra_payment: дополнительный ежемесячный платёж (сверх обязательного)
            
        Returns:
            Список словарей с информацией о каждом месяце:
            - month: номер месяца
            - payment: общий платёж за месяц
            - interest: проценты за месяц
            - principal: погашение основного долга
            - balance: остаток долга после платежа
        """
        schedule = []
        balance = self.principal
        month = 0
        total_payment = self.current_payment + extra_payment
        
        while balance > 0 and month < 600:  # Ограничение в 50 лет
            # Проценты за текущий месяц
            interest = balance * self.monthly_rate
            
            # Часть платежа, идущая в основной долг
            if total_payment - interest >= balance:
                # Последний платёж
                principal_payment = balance
                actual_payment = interest + balance
            else:
                principal_payment = total_payment - interest
                actual_payment = total_payment
            
            balance_before = balance
            balance -= principal_payment
            
            schedule.append({
                'month': month + 1,
                'payment': round(actual_payment, 2),
                'interest': round(interest, 2),
                'principal': round(principal_payment, 2),
                'balance_before': round(balance_before, 2),
                'balance_after': round(balance, 2)
            })
            
            month += 1
            
            # Защита от бесконечного цикла
            if month > 1200:
                break
        
        return schedule

    def generate_payment_schedule_without_extra(self) -> list:
        """
        Генерирует график платежей БЕЗ досрочного погашения (для сравнения).
        """
        schedule = []
        balance = self.principal
        month = 0
        
        while balance > 0 and month < 600:
            interest = balance * self.monthly_rate
            
            if self.current_payment - interest >= balance:
                principal_payment = balance
                actual_payment = interest + balance
            else:
                principal_payment = self.current_payment - interest
                actual_payment = self.current_payment
            
            balance_before = balance
            balance -= principal_payment
            
            schedule.append({
                'month': month + 1,
                'payment': round(actual_payment, 2),
                'interest': round(interest, 2),
                'principal': round(principal_payment, 2),
                'balance_before': round(balance_before, 2),
                'balance_after': round(balance, 2)
            })
            
            month += 1
            
            if month > 1200:
                break
        
        return schedule


# --- Тестовый запуск ---
if __name__ == "__main__":
    PRINCIPAL = 5243334.86
    ANNUAL_RATE = 1.5
    REMAINING_YEARS = 16
    REMAINING_MONTHS = 2
    EXTRA_PAYMENT = 80000 - 30315.74

    calc = MortgageCalculator(PRINCIPAL, ANNUAL_RATE, REMAINING_YEARS, REMAINING_MONTHS)
    result = calc.calculate_early_repayment(EXTRA_PAYMENT)

    if result:
        print("\n" + "=" * 60)
        print("РЕЗУЛЬТАТЫ РАСЧЕТА ДОСРОЧНОГО ПОГАШЕНИЯ ИПОТЕКИ")
        print("=" * 60)
        print(f"Текущий остаток долга: {calc.principal:,.2f} ₽")
        print(f"Текущий обязательный платеж: {calc.current_payment:,.2f} ₽")
        print(f"Планируемый платеж (с досрочкой): {calc.current_payment + EXTRA_PAYMENT:,.2f} ₽")
        print("-" * 60)
        print(f"Новый срок погашения: {result['new_term_months']} мес. ({result['new_term_years']:.1f} лет)")
        print(f"Сокращение срока: {result['months_saved']} мес. ({result['months_saved']/12:.1f} лет)")
        print(f"Переплата по процентам: {result['total_interest_paid']:,.2f} ₽")
        print(f"Экономия на процентах: {result['interest_saved']:,.2f} ₽")
        print("=" * 60 + "\n")
        
        # Тест графика платежей
        schedule = calc.generate_payment_schedule(EXTRA_PAYMENT)
        print(f"График платежей (первые 12 месяцев):")
        print("-" * 70)
        print(f"{'Мес.':<5} {'Платёж':<12} {'Проценты':<12} {'Осн. долг':<12} {'Остаток':<12}")
        print("-" * 70)
        for row in schedule[:12]:
            print(f"{row['month']:<5} {row['payment']:>10,.2f} ₽ {row['interest']:>10,.2f} ₽ "
                  f"{row['principal']:>10,.2f} ₽ {row['balance_after']:>10,.2f} ₽")