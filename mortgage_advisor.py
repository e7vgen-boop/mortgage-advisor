"""
Модуль 4: Умный советник по ипотеке.
Интегрирует все предыдущие модули и выдаёт итоговую рекомендацию.

Запуск: python mortgage_advisor.py
"""

import sys
from datetime import datetime

# Импортируем наши модули
from mortgage_core import MortgageCalculator
from savings_simulator import SavingsSimulator, compare_strategies, print_comparison, print_savings_table
from cbr_data_provider import CBRDataProvider


class MortgageAdvisor:
    """
    Умный советник по ипотеке.
    Анализирует вашу ситуацию и даёт рекомендацию:
    гасить ипотеку досрочно или копить на вкладе.
    """
    
    def __init__(self, principal: float, annual_rate: float, 
                 remaining_years: int, remaining_months: int,
                 monthly_extra: float):
        """
        Инициализация советника.
        
        Args:
            principal: остаток основного долга
            annual_rate: годовая ставка по ипотеке (%)
            remaining_years: оставшиеся годы
            remaining_months: оставшиеся месяцы
            monthly_extra: сумма, доступная для досрочки или накопления
        """
        self.principal = principal
        self.annual_rate = annual_rate
        self.remaining_years = remaining_years
        self.remaining_months = remaining_months
        self.monthly_extra = monthly_extra
        
        # Инициализируем компоненты
        self.mortgage_calc = MortgageCalculator(
            principal, annual_rate, remaining_years, remaining_months
        )
        self.cbr_provider = CBRDataProvider()
        self.savings_simulator = SavingsSimulator(monthly_deposit=monthly_extra)
        
        # Результаты
        self.mortgage_result = None
        self.recommended_rate = None
        self.comparison_result = None
    
    def analyze(self) -> dict:
        """
        Проводит полный анализ и возвращает результаты.
        """
        print("\n" + "=" * 70)
        print("🔍 АНАЛИЗ ФИНАНСОВОЙ СИТУАЦИИ")
        print("=" * 70)
        
        # 1. Расчёт ипотеки
        print("\n📊 1. РАСЧЁТ ИПОТЕКИ")
        print("-" * 40)
        self.mortgage_result = self.mortgage_calc.calculate_early_repayment(self.monthly_extra)
        
        if not self.mortgage_result:
            print("❌ Ошибка в расчёте ипотеки.")
            return None
        
        print(f"   Остаток долга: {self.principal:,.2f} ₽")
        print(f"   Ставка по ипотеке: {self.annual_rate}% годовых")
        print(f"   Обязательный платёж: {self.mortgage_calc.current_payment:,.2f} ₽")
        print(f"   Дополнительный взнос: {self.monthly_extra:,.2f} ₽")
        print(f"   Новый платёж (всего): {self.mortgage_calc.current_payment + self.monthly_extra:,.2f} ₽")
        print(f"   Срок при досрочке: {self.mortgage_result['new_term_months']} мес. "
              f"({self.mortgage_result['new_term_years']:.1f} лет)")
        print(f"   Экономия на процентах: {self.mortgage_result['interest_saved']:,.2f} ₽")
        
        # 2. Получение актуальных ставок
        print("\n📈 2. АКТУАЛЬНЫЕ СТАВКИ ПО ВКЛАДАМ")
        print("-" * 40)
        
        self.recommended_rate = self.cbr_provider.get_recommended_rate(
            term_months=self.mortgage_result['new_term_months']
        )
        
        all_rates = self.cbr_provider.get_all_rates()
        print(f"   Ключевая ставка ЦБ РФ: {all_rates['key_rate']}%")
        print(f"   Макс. ставка топ-10 банков: {all_rates['max_rate_top10']}%")
        print(f"   Рекомендуемая ставка для расчёта: {self.recommended_rate}%")
        
        # 3. Моделирование накоплений
        print("\n💰 3. МОДЕЛИРОВАНИЕ НАКОПЛЕНИЙ")
        print("-" * 40)
        
        savings_result = self.savings_simulator.simulate(
            annual_rate=self.recommended_rate,
            months=self.mortgage_result['new_term_months']
        )
        
        print(f"   Срок накопления: {self.mortgage_result['new_term_months']} мес.")
        print(f"   Ежемесячное пополнение: {self.monthly_extra:,.2f} ₽")
        print(f"   Итоговая сумма на счёте: {savings_result['final_balance']:,.2f} ₽")
        print(f"   Из них процентов: {savings_result['total_interest']:,.2f} ₽")
        
        # 4. Сравнение стратегий
        print("\n⚖️ 4. СРАВНЕНИЕ СТРАТЕГИЙ")
        print("-" * 40)
        
        mortgage_savings = self.mortgage_result['interest_saved']
        final_savings = savings_result['final_balance']
        difference = final_savings - mortgage_savings
        
        self.comparison_result = {
            'months': self.mortgage_result['new_term_months'],
            'extra_payment': self.monthly_extra,
            'deposit_rate': self.recommended_rate,
            'mortgage_savings': mortgage_savings,
            'savings_final_balance': final_savings,
            'savings_total_interest': savings_result['total_interest'],
            'difference': difference,
            'recommendation': 'НАКОПЛЕНИЕ' if difference > 0 else 'ДОСРОЧНОЕ ПОГАШЕНИЕ'
        }
        
        print(f"   Экономия при досрочном погашении: {mortgage_savings:,.2f} ₽")
        print(f"   Накоплено на вкладе: {final_savings:,.2f} ₽")
        
        if difference > 0:
            print(f"   ✅ НАКОПЛЕНИЕ ВЫГОДНЕЕ на {difference:,.2f} ₽")
        elif difference < 0:
            print(f"   ❌ ДОСРОЧНОЕ ПОГАШЕНИЕ ВЫГОДНЕЕ на {-difference:,.2f} ₽")
        else:
            print(f"   ⚪ Стратегии равноценны")
        
        return self.comparison_result
    
    def print_recommendation(self):
        """
        Выводит подробную рекомендацию.
        """
        if not self.comparison_result:
            print("Сначала выполните analyze()")
            return
        
        print("\n" + "=" * 70)
        print("📋 ИТОГОВАЯ РЕКОМЕНДАЦИЯ")
        print("=" * 70)
        
        difference = self.comparison_result['difference']
        
        if difference > 0:
            print("""
✅ РЕКОМЕНДУЕТСЯ: НАКАПЛИВАТЬ СРЕДСТВА НА ВКЛАДЕ

Почему это выгодно:
- Ваша ставка по ипотеке (1.5%) значительно ниже рыночных ставок по вкладам.
- Деньги на вкладе приносят доход, который превышает экономию от досрочного погашения.
- Вы сохраняете ликвидность — деньги всегда доступны на случай непредвиденных расходов.

План действий:
1. Откройте накопительный счёт с приветственной ставкой (ВТБ, Альфа-Банк).
2. Ежемесячно откладывайте ~50 000 ₽.
3. Раз в 3-6 месяцев переводите накопленное на срочный вклад.
4. Через 5-6 лет, когда сумма на вкладе превысит остаток долга, 
   вы сможете при желании закрыть ипотеку досрочно и остаться с прибылью.
""")
        else:
            print("""
⚠️ РЕКОМЕНДУЕТСЯ: ДОСРОЧНОЕ ПОГАШЕНИЕ ИПОТЕКИ

Почему это выгодно:
- Текущие рыночные ставки по вкладам ниже, чем экономия от досрочного погашения.
- Вы быстрее освободитесь от кредитных обязательств.
- Психологический комфорт от отсутствия долга.

План действий:
1. Увеличьте ежемесячный платёж по ипотеке до {:.0f} ₽.
2. Срок кредита сократится до {} месяцев.
3. Экономия на процентах составит {:,.2f} ₽.
""".format(
                self.mortgage_calc.current_payment + self.monthly_extra,
                self.mortgage_result['new_term_months'],
                self.mortgage_result['interest_saved']
            ))
        
        print("=" * 70)
    
    def print_detailed_table(self):
        """
        Выводит детальную таблицу накоплений.
        """
        if not self.savings_simulator.history:
            print("Сначала выполните analyze()")
            return
        
        print_savings_table(self.savings_simulator.history, limit=12)
    
    def export_to_excel(self, filename: str = "mortgage_analysis.xlsx"):
        """
        Экспортирует результаты анализа в Excel.
        """
        try:
            import pandas as pd
            from openpyxl import Workbook
            
            with pd.ExcelWriter(filename, engine='openpyxl') as writer:
                # Лист 1: Основные результаты
                results_df = pd.DataFrame([{
                    'Параметр': 'Остаток долга',
                    'Значение': f"{self.principal:,.2f} ₽"
                }, {
                    'Параметр': 'Ставка по ипотеке',
                    'Значение': f"{self.annual_rate}%"
                }, {
                    'Параметр': 'Ежемесячный дополнительный взнос',
                    'Значение': f"{self.monthly_extra:,.2f} ₽"
                }, {
                    'Параметр': 'Рекомендуемая ставка по вкладу',
                    'Значение': f"{self.recommended_rate}%"
                }, {
                    'Параметр': 'Срок при досрочном погашении',
                    'Значение': f"{self.mortgage_result['new_term_months']} мес."
                }, {
                    'Параметр': 'Экономия при досрочном погашении',
                    'Значение': f"{self.mortgage_result['interest_saved']:,.2f} ₽"
                }, {
                    'Параметр': 'Накоплено на вкладе',
                    'Значение': f"{self.comparison_result['savings_final_balance']:,.2f} ₽"
                }, {
                    'Параметр': 'Разница',
                    'Значение': f"{self.comparison_result['difference']:,.2f} ₽"
                }, {
                    'Параметр': 'Рекомендация',
                    'Значение': self.comparison_result['recommendation']
                }])
                results_df.to_excel(writer, sheet_name='Результаты', index=False)
                
                # Лист 2: История накоплений
                if self.savings_simulator.history:
                    history_df = pd.DataFrame(self.savings_simulator.history)
                    history_df.to_excel(writer, sheet_name='История накоплений', index=False)
                
                print(f"\n✅ Результаты экспортированы в файл: {filename}")
                
        except ImportError:
            print("\n⚠️ Для экспорта в Excel установите библиотеки:")
            print("   pip install pandas openpyxl")


# ----------------------------------------------------------------------
# ЗАПУСК ПРОГРАММЫ
# ----------------------------------------------------------------------

if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("🏠 УМНЫЙ СОВЕТНИК ПО ИПОТЕКЕ")
    print("=" * 70)
    print(f"Дата анализа: {datetime.now().strftime('%d.%m.%Y %H:%M')}")
    
    # Ваши данные
    PRINCIPAL = 5243334.86          # Остаток основного долга
    ANNUAL_RATE = 1.5               # Ставка по ипотеке (%)
    REMAINING_YEARS = 16            # Оставшиеся годы
    REMAINING_MONTHS = 2            # Оставшиеся месяцы
    MONTHLY_EXTRA = 80000 - 30315.74  # Дополнительный взнос (~49684.26 ₽)
    
    # Создаём советника
    advisor = MortgageAdvisor(
        principal=PRINCIPAL,
        annual_rate=ANNUAL_RATE,
        remaining_years=REMAINING_YEARS,
        remaining_months=REMAINING_MONTHS,
        monthly_extra=MONTHLY_EXTRA
    )
    
    # Запускаем анализ
    result = advisor.analyze()
    
    if result:
        # Выводим рекомендацию
        advisor.print_recommendation()
        
        # Выводим детальную таблицу
        advisor.print_detailed_table()
        
        # Пробуем экспортировать в Excel
        advisor.export_to_excel()
    
    print("\n" + "=" * 70)
    print("АНАЛИЗ ЗАВЕРШЁН")
    print("=" * 70 + "\n")