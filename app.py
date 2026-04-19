"""
Веб-интерфейс для Умного Советника по Ипотеке
Версия 2.0 — с графиком платежей и стратегией приветственных ставок
Запуск: streamlit run app.py
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime, timedelta

# Импортируем наши модули
from mortgage_core import MortgageCalculator
from savings_simulator import SavingsSimulator
from cbr_data_provider import CBRDataProvider


# ----------------------------------------------------------------------
# ВСПОМОГАТЕЛЬНАЯ ФУНКЦИЯ ДЛЯ СТРАТЕГИИ С ПРИВЕТСТВЕННЫМИ СТАВКАМИ
# ----------------------------------------------------------------------

def calculate_welcome_strategy(deposit_amount: float, months: int, base_rate: float) -> dict:
    """
    Моделирует стратегию с приветственными ставками.
    Возвращает историю накоплений и итоговую сумму.
    """
    rate_schedule = [
        (1, 3, 19.0),    # ВТБ приветственная на 3 месяца
        (4, 6, 15.5),    # Газпромбанк вклад на 3 месяца
        (7, 12, 14.5),   # Альфа-Банк вклад на 6 месяцев
        (13, months, base_rate)  # Остальное время — базовая ставка
    ]
    
    balance = 0.0
    total_deposited = 0.0
    history = []
    
    for month in range(1, months + 1):
        current_rate = base_rate
        for start_m, end_m, rate in rate_schedule:
            if start_m <= month <= end_m:
                current_rate = rate
                break
        
        monthly_rate = current_rate / 100 / 12
        balance += deposit_amount
        total_deposited += deposit_amount
        interest = balance * monthly_rate
        balance += interest
        
        history.append({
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
        'history': history
    }


# ----------------------------------------------------------------------
# НАСТРОЙКА СТРАНИЦЫ
# ----------------------------------------------------------------------

st.set_page_config(
    page_title="Умный Советник по Ипотеке",
    page_icon="🏠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ----------------------------------------------------------------------
# CSS ДЛЯ УЛУЧШЕНИЯ ВНЕШНЕГО ВИДА
# ----------------------------------------------------------------------

st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.5rem;
        font-weight: bold;
        color: #333;
        margin-top: 1.5rem;
        margin-bottom: 1rem;
    }
    .positive-result {
        background-color: #d4edda;
        border-left: 5px solid #28a745;
        padding: 1rem;
        border-radius: 5px;
    }
    .negative-result {
        background-color: #f8d7da;
        border-left: 5px solid #dc3545;
        padding: 1rem;
        border-radius: 5px;
    }
    .info-box {
        background-color: #e7f3ff;
        border-left: 5px solid #1f77b4;
        padding: 1rem;
        border-radius: 5px;
    }
    .metric-card {
        background-color: #f8f9fa;
        padding: 1rem;
        border-radius: 10px;
        box-shadow: 2px 2px 5px rgba(0,0,0,0.1);
        text-align: center;
    }
    .metric-value {
        font-size: 1.8rem;
        font-weight: bold;
        color: #1f77b4;
    }
    .metric-label {
        font-size: 1rem;
        color: #666;
    }
    .footer {
        text-align: center;
        margin-top: 3rem;
        padding: 1rem;
        color: #999;
        border-top: 1px solid #ddd;
    }
</style>
""", unsafe_allow_html=True)


# ----------------------------------------------------------------------
# ЗАГОЛОВОК
# ----------------------------------------------------------------------

st.markdown('<div class="main-header">🏠 Умный Советник по Ипотеке</div>', unsafe_allow_html=True)
st.markdown(f'<p style="text-align: center; color: #666;">Дата анализа: {datetime.now().strftime("%d.%m.%Y %H:%M")}</p>', unsafe_allow_html=True)

st.markdown("---")


# ----------------------------------------------------------------------
# БОКОВАЯ ПАНЕЛЬ — ВВОД ДАННЫХ
# ----------------------------------------------------------------------

with st.sidebar:
    st.markdown("## 📊 Параметры ипотеки")
    
    principal = st.number_input(
        "Остаток основного долга (₽)",
        value=5_243_334.86,
        step=100_000.0,
        format="%.2f",
        help="Сумма, которую вы ещё должны банку"
    )
    
    annual_rate = st.number_input(
        "Процентная ставка по ипотеке (%)",
        value=1.5,
        step=0.1,
        format="%.2f",
        help="Годовая ставка по вашему кредиту"
    )
    
    col1, col2 = st.columns(2)
    with col1:
        remaining_years = st.number_input(
            "Оставшиеся годы",
            value=16,
            step=1,
            min_value=0
        )
    with col2:
        remaining_months = st.number_input(
            "Оставшиеся месяцы",
            value=2,
            step=1,
            min_value=0,
            max_value=11
        )
    
    current_payment = st.number_input(
        "Текущий ежемесячный платёж (₽)",
        value=30_315.74,
        step=1000.0,
        format="%.2f"
    )
    
    st.markdown("---")
    st.markdown("## 💰 Дополнительный взнос")
    
    extra_payment = st.number_input(
        "Сумма для досрочки / накопления (₽)",
        value=50_000.0,
        step=5_000.0,
        format="%.2f",
        help="Сумма, которую вы готовы ежемесячно направлять на досрочное погашение ИЛИ на вклад"
    )
    
    st.markdown("---")
    st.markdown("## 📈 Параметры вклада")
    
    use_custom_rate = st.checkbox(
        "Использовать свою ставку",
        value=False,
        help="Если не отмечено — используется актуальная рыночная ставка"
    )
    
    if use_custom_rate:
        custom_rate = st.number_input(
            "Ставка по вкладу (%)",
            value=13.5,
            step=0.5,
            format="%.1f"
        )
    else:
        custom_rate = None
    
    use_welcome_strategy = st.checkbox(
        "🔥 Использовать стратегию с приветственными ставками",
        value=False,
        help="Моделирует перекладывание денег между банками для получения повышенных ставок"
    )
    
    if use_welcome_strategy:
        st.info("💡 Стратегия: ВТБ (19% на 3 мес) → Газпромбанк (15.5% на 3 мес) → "
                "Альфа-Банк (14.5% на 6 мес) → далее базовая ставка")
    
    st.markdown("---")
    
    analyze_button = st.button("🔍 Провести анализ", type="primary", use_container_width=True)


# ----------------------------------------------------------------------
# ОСНОВНОЙ КОНТЕНТ
# ----------------------------------------------------------------------

if analyze_button:
    with st.spinner("🔄 Выполняем расчёты... Пожалуйста, подождите."):
        
        # ------------------------------------------------------------------
        # 1. РАСЧЁТ ИПОТЕКИ
        # ------------------------------------------------------------------
        
        calc = MortgageCalculator(principal, annual_rate, remaining_years, remaining_months)
        mortgage_result = calc.calculate_early_repayment(extra_payment)
        
        if not mortgage_result:
            st.error("❌ Ошибка в расчёте ипотеки. Проверьте введённые данные.")
            st.stop()
        
        # Генерируем график платежей
        payment_schedule = calc.generate_payment_schedule(extra_payment)
        payment_schedule_without = calc.generate_payment_schedule_without_extra()
        
        # ------------------------------------------------------------------
        # 2. ПОЛУЧЕНИЕ СТАВКИ
        # ------------------------------------------------------------------
        
        if use_custom_rate:
            deposit_rate = custom_rate
            rate_source = "пользовательская"
        else:
            try:
                provider = CBRDataProvider()
                deposit_rate = provider.get_recommended_rate(term_months=mortgage_result['new_term_months'])
                rate_source = "на основе данных ЦБ РФ"
            except Exception as e:
                # Fallback при ошибке получения данных ЦБ
                deposit_rate = 13.5
                rate_source = "рыночная (fallback)"
        
        # ------------------------------------------------------------------
        # 3. МОДЕЛИРОВАНИЕ НАКОПЛЕНИЙ
        # ------------------------------------------------------------------
        
        simulator = SavingsSimulator(monthly_deposit=extra_payment)
        savings_result = simulator.simulate(deposit_rate, mortgage_result['new_term_months'])
        
        welcome_result = None
        if use_welcome_strategy:
            welcome_result = calculate_welcome_strategy(
                deposit_amount=extra_payment,
                months=mortgage_result['new_term_months'],
                base_rate=deposit_rate
            )
        
        # ------------------------------------------------------------------
        # 4. СРАВНЕНИЕ
        # ------------------------------------------------------------------
        
        mortgage_savings = mortgage_result['interest_saved']
        final_savings_standard = savings_result['final_balance']
        difference_standard = final_savings_standard - mortgage_savings
        
        if welcome_result:
            final_savings_welcome = welcome_result['final_balance']
            difference_welcome = final_savings_welcome - mortgage_savings
        
        # ------------------------------------------------------------------
        # ОТОБРАЖЕНИЕ РЕЗУЛЬТАТОВ
        # ------------------------------------------------------------------
        
        st.markdown("---")
        
        # Ключевые метрики
        st.markdown('<div class="sub-header">📊 Ключевые показатели</div>', unsafe_allow_html=True)
        
        if use_welcome_strategy:
            st.markdown("#### 📌 Стандартный сценарий (фиксированная ставка)")
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-value">{mortgage_result['new_term_months']}</div>
                    <div class="metric-label">месяцев до закрытия</div>
                    <small>({mortgage_result['new_term_years']:.1f} лет)</small>
                </div>
                """, unsafe_allow_html=True)
            with col2:
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-value">{mortgage_savings:,.0f} ₽</div>
                    <div class="metric-label">экономия при досрочке</div>
                </div>
                """, unsafe_allow_html=True)
            with col3:
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-value">{final_savings_standard:,.0f} ₽</div>
                    <div class="metric-label">накоплено (фикс. ставка)</div>
                </div>
                """, unsafe_allow_html=True)
            with col4:
                diff_color = "#28a745" if difference_standard > 0 else "#dc3545"
                diff_symbol = "▲" if difference_standard > 0 else "▼"
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-value" style="color: {diff_color};">{diff_symbol} {abs(difference_standard):,.0f} ₽</div>
                    <div class="metric-label">преимущество</div>
                </div>
                """, unsafe_allow_html=True)
            
            st.markdown("#### 🔥 Активная стратегия (приветственные ставки)")
            col1, col2, col3 = st.columns(3)
            with col1:
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-value">{welcome_result['final_balance']:,.0f} ₽</div>
                    <div class="metric-label">накоплено (активная)</div>
                </div>
                """, unsafe_allow_html=True)
            with col2:
                extra_gain = welcome_result['final_balance'] - final_savings_standard
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-value" style="color: #28a745;">+{extra_gain:,.0f} ₽</div>
                    <div class="metric-label">доп. доход от стратегии</div>
                </div>
                """, unsafe_allow_html=True)
            with col3:
                diff_color_w = "#28a745" if difference_welcome > 0 else "#dc3545"
                diff_symbol_w = "▲" if difference_welcome > 0 else "▼"
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-value" style="color: {diff_color_w};">{diff_symbol_w} {abs(difference_welcome):,.0f} ₽</div>
                    <div class="metric-label">преимущество над досрочкой</div>
                </div>
                """, unsafe_allow_html=True)
        else:
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-value">{mortgage_result['new_term_months']}</div>
                    <div class="metric-label">месяцев до закрытия</div>
                    <small>({mortgage_result['new_term_years']:.1f} лет)</small>
                </div>
                """, unsafe_allow_html=True)
            with col2:
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-value">{mortgage_savings:,.0f} ₽</div>
                    <div class="metric-label">экономия при досрочке</div>
                </div>
                """, unsafe_allow_html=True)
            with col3:
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-value">{final_savings_standard:,.0f} ₽</div>
                    <div class="metric-label">накоплено на вкладе</div>
                </div>
                """, unsafe_allow_html=True)
            with col4:
                diff_color = "#28a745" if difference_standard > 0 else "#dc3545"
                diff_symbol = "▲" if difference_standard > 0 else "▼"
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-value" style="color: {diff_color};">{diff_symbol} {abs(difference_standard):,.0f} ₽</div>
                    <div class="metric-label">преимущество</div>
                </div>
                """, unsafe_allow_html=True)
        
        st.markdown("---")
        
        # ------------------------------------------------------------------
        # РЕКОМЕНДАЦИЯ
        # ------------------------------------------------------------------
        
        st.markdown('<div class="sub-header">📋 Рекомендация</div>', unsafe_allow_html=True)
        
        if use_welcome_strategy:
            best_savings = max(final_savings_standard, welcome_result['final_balance'])
            best_diff = best_savings - mortgage_savings
            if best_diff > 0:
                st.markdown(f"""
                <div class="positive-result">
                    <h3 style="color: #28a745; margin: 0;">✅ РЕКОМЕНДУЕТСЯ: НАКАПЛИВАТЬ НА ВКЛАДЕ</h3>
                    <p><strong>Лучший результат даёт накопление (преимущество {best_diff:,.0f} ₽).</strong></p>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div class="negative-result">
                    <h3 style="color: #dc3545; margin: 0;">⚠️ РЕКОМЕНДУЕТСЯ: ДОСРОЧНОЕ ПОГАШЕНИЕ</h3>
                </div>
                """, unsafe_allow_html=True)
        else:
            if difference_standard > 0:
                st.markdown(f"""
                <div class="positive-result">
                    <h3 style="color: #28a745; margin: 0;">✅ РЕКОМЕНДУЕТСЯ: НАКАПЛИВАТЬ НА ВКЛАДЕ</h3>
                    <p><strong>Накопление выгоднее досрочного погашения на {difference_standard:,.2f} ₽</strong></p>
                    <p>Ваша ставка по ипотеке ({annual_rate}%) значительно ниже рыночной ставки по вкладам ({deposit_rate}%).</p>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div class="negative-result">
                    <h3 style="color: #dc3545; margin: 0;">⚠️ РЕКОМЕНДУЕТСЯ: ДОСРОЧНОЕ ПОГАШЕНИЕ</h3>
                    <p><strong>Досрочное погашение выгоднее накопления на {abs(difference_standard):,.2f} ₽</strong></p>
                </div>
                """, unsafe_allow_html=True)
        
        st.markdown("---")
        
        # ------------------------------------------------------------------
        # ДЕТАЛЬНАЯ ИНФОРМАЦИЯ
        # ------------------------------------------------------------------
        
        col_left, col_right = st.columns(2)
        
        with col_left:
            st.markdown("### 🏦 Информация об ипотеке")
            
            info_df = pd.DataFrame([
                ["Остаток долга", f"{principal:,.2f} ₽"],
                ["Ставка по ипотеке", f"{annual_rate}% годовых"],
                ["Обязательный платёж", f"{calc.current_payment:,.2f} ₽"],
                ["Дополнительный взнос", f"{extra_payment:,.2f} ₽"],
                ["Новый платёж", f"{calc.current_payment + extra_payment:,.2f} ₽"],
                ["Новый срок", f"{mortgage_result['new_term_months']} мес. ({mortgage_result['new_term_years']:.1f} лет)"],
                ["Сокращение срока", f"{mortgage_result['months_saved']} мес. ({mortgage_result['months_saved']/12:.1f} лет)"],
                ["Экономия на процентах", f"{mortgage_savings:,.2f} ₽"],
            ], columns=["Параметр", "Значение"])
            
            st.dataframe(info_df, hide_index=True, use_container_width=True)
        
        with col_right:
            st.markdown("### 💰 Информация о вкладе")
            
            savings_df = pd.DataFrame([
                ["Ставка по вкладу", f"{deposit_rate}% ({rate_source})"],
                ["Срок накопления", f"{mortgage_result['new_term_months']} месяцев"],
                ["Ежемесячное пополнение", f"{extra_payment:,.2f} ₽"],
                ["Всего внесено", f"{savings_result['total_deposited']:,.2f} ₽"],
                ["Начислено процентов", f"{savings_result['total_interest']:,.2f} ₽"],
                ["Итоговая сумма", f"{final_savings_standard:,.2f} ₽"],
            ], columns=["Параметр", "Значение"])
            
            st.dataframe(savings_df, hide_index=True, use_container_width=True)
        
        st.markdown("---")
        
        # ------------------------------------------------------------------
        # ГРАФИК ПЛАТЕЖЕЙ ПО ИПОТЕКЕ
        # ------------------------------------------------------------------
        
        st.markdown('<div class="sub-header">📅 График платежей по ипотеке</div>', unsafe_allow_html=True)
        
        tab1, tab2, tab3 = st.tabs(["📊 График остатка долга", "📈 Структура платежей", "📋 Таблица платежей"])
        
        with tab1:
            months_list = [p['month'] for p in payment_schedule]
            balance_list = [p['balance_after'] for p in payment_schedule]
            balance_without_list = [p['balance_after'] for p in payment_schedule_without[:len(months_list)]]
            
            fig_balance = go.Figure()
            
            fig_balance.add_trace(go.Scatter(
                x=months_list, y=balance_list, mode='lines',
                name='С досрочным погашением',
                line=dict(color='#1f77b4', width=3),
                fill='tozeroy', fillcolor='rgba(31, 119, 180, 0.1)'
            ))
            
            fig_balance.add_trace(go.Scatter(
                x=months_list[:len(balance_without_list)],
                y=balance_without_list, mode='lines',
                name='Без досрочного погашения',
                line=dict(color='#ff7f0e', width=2, dash='dash')
            ))
            
            fig_balance.update_layout(
                title="Уменьшение остатка долга по месяцам",
                xaxis_title="Месяц", yaxis_title="Остаток долга (₽)",
                hovermode='x unified', height=450,
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
            )
            
            st.plotly_chart(fig_balance, use_container_width=True)
            
            close_date = datetime.now() + timedelta(days=30 * mortgage_result['new_term_months'])
            st.info(f"📅 При досрочном погашении кредит будет полностью закрыт примерно: **{close_date.strftime('%B %Y')}**")
        
        with tab2:
            display_months = min(24, len(payment_schedule))
            months_display = [p['month'] for p in payment_schedule[:display_months]]
            interest_display = [p['interest'] for p in payment_schedule[:display_months]]
            principal_display = [p['principal'] for p in payment_schedule[:display_months]]
            
            fig_structure = go.Figure()
            
            fig_structure.add_trace(go.Bar(
                x=months_display, y=interest_display, name='Проценты', marker_color='#dc3545'
            ))
            
            fig_structure.add_trace(go.Bar(
                x=months_display, y=principal_display, name='Основной долг', marker_color='#28a745'
            ))
            
            fig_structure.update_layout(
                title=f"Структура ежемесячных платежей (первые {display_months} месяцев)",
                xaxis_title="Месяц", yaxis_title="Сумма (₽)",
                barmode='stack', hovermode='x unified', height=450,
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
            )
            
            st.plotly_chart(fig_structure, use_container_width=True)
        
        with tab3:
            st.markdown("#### Детальная таблица платежей (первые 24 месяца)")
            
            table_data = []
            for p in payment_schedule[:24]:
                table_data.append({
                    "Месяц": p['month'],
                    "Платёж (₽)": f"{p['payment']:,.2f}",
                    "Проценты (₽)": f"{p['interest']:,.2f}",
                    "Осн. долг (₽)": f"{p['principal']:,.2f}",
                    "Остаток (₽)": f"{p['balance_after']:,.2f}"
                })
            
            st.dataframe(pd.DataFrame(table_data), hide_index=True, use_container_width=True)
            
            full_schedule_df = pd.DataFrame(payment_schedule)
            csv = full_schedule_df.to_csv(index=False).encode('utf-8-sig')
            st.download_button(
                label="📥 Скачать полный график платежей (CSV)",
                data=csv,
                file_name=f"payment_schedule_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv"
            )
        
        st.markdown("---")
        
        # ------------------------------------------------------------------
        # ГРАФИК РОСТА НАКОПЛЕНИЙ
        # ------------------------------------------------------------------
        
        st.markdown('<div class="sub-header">📈 График роста накоплений (фиксированная ставка)</div>', unsafe_allow_html=True)
        
        history = savings_result['history']
        months = [h['month'] for h in history]
        balances = [h['balance'] for h in history]
        deposited = [h['deposited'] for h in history]
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=months, y=balances, mode='lines', name='Сумма на счёте',
            line=dict(color='#1f77b4', width=3),
            fill='tozeroy', fillcolor='rgba(31, 119, 180, 0.1)'
        ))
        
        fig.add_trace(go.Scatter(
            x=months, y=deposited, mode='lines', name='Внесено средств',
            line=dict(color='#2ca02c', width=2, dash='dash')
        ))
        
        fig.add_hline(y=mortgage_savings, line_dash="dot", line_color="orange",
                     annotation_text=f"Экономия при досрочке: {mortgage_savings:,.0f} ₽",
                     annotation_position="bottom right")
        
        fig.update_layout(
            title="Прогноз роста накоплений на вкладе",
            xaxis_title="Месяц", yaxis_title="Сумма (₽)",
            hovermode='x unified', height=500,
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        
        st.plotly_chart(fig, use_container_width=True)
        
        # ------------------------------------------------------------------
        # ГРАФИК ДЛЯ АКТИВНОЙ СТРАТЕГИИ
        # ------------------------------------------------------------------
        
        if use_welcome_strategy:
            st.markdown('<div class="sub-header">📈 Рост накоплений (активная стратегия)</div>', unsafe_allow_html=True)
            
            welcome_history = welcome_result['history']
            months_w = [h['month'] for h in welcome_history]
            balances_w = [h['balance'] for h in welcome_history]
            
            fig_w = go.Figure()
            fig_w.add_trace(go.Scatter(
                x=months_w, y=balances_w, mode='lines', name='Активная стратегия',
                line=dict(color='#ff7f0e', width=3),
                fill='tozeroy', fillcolor='rgba(255, 127, 14, 0.1)'
            ))
            fig_w.add_hline(y=mortgage_savings, line_dash="dot", line_color="orange",
                           annotation_text=f"Экономия при досрочке: {mortgage_savings:,.0f} ₽")
            fig_w.update_layout(
                title="Прогноз роста накоплений с приветственными ставками",
                xaxis_title="Месяц", yaxis_title="Сумма (₽)",
                hovermode='x unified', height=400
            )
            st.plotly_chart(fig_w, use_container_width=True)
        
        # ------------------------------------------------------------------
        # СРАВНЕНИЕ СТРАТЕГИЙ (ГИСТОГРАММА)
        # ------------------------------------------------------------------
        
        st.markdown('<div class="sub-header">⚖️ Сравнение стратегий</div>', unsafe_allow_html=True)
        
        fig2 = go.Figure()
        
        if use_welcome_strategy:
            strategies = ['Досрочное погашение', 'Накопление (фикс. ставка)', 'Накопление (активная)']
            values = [mortgage_savings, final_savings_standard, welcome_result['final_balance']]
            colors = ['#ff7f0e', '#1f77b4', '#2ca02c']
        else:
            strategies = ['Досрочное погашение', 'Накопление на вкладе']
            values = [mortgage_savings, final_savings_standard]
            colors = ['#ff7f0e', '#1f77b4']
        
        fig2.add_trace(go.Bar(
            x=strategies, y=values, marker_color=colors,
            text=[f"{v:,.0f} ₽" for v in values],
            textposition='outside', textfont=dict(size=14)
        ))
        
        fig2.update_layout(
            title="Итоговый результат стратегий",
            yaxis_title="Сумма (₽)", height=400, showlegend=False
        )
        
        st.plotly_chart(fig2, use_container_width=True)
        
        # ------------------------------------------------------------------
        # ЭКСПОРТ В EXCEL
        # ------------------------------------------------------------------
        
        st.markdown("---")
        
        col1, col2, col3 = st.columns([2, 1, 2])
        with col2:
            if st.button("📥 Скачать полный отчёт в Excel", use_container_width=True):
                from io import BytesIO
                
                output = BytesIO()
                with pd.ExcelWriter(output, engine='openpyxl') as writer:
                    results_df = pd.DataFrame([
                        ["Остаток долга", f"{principal:,.2f} ₽"],
                        ["Ставка по ипотеке", f"{annual_rate}%"],
                        ["Дополнительный взнос", f"{extra_payment:,.2f} ₽"],
                        ["Ставка по вкладу", f"{deposit_rate}%"],
                        ["Новый срок (мес.)", mortgage_result['new_term_months']],
                        ["Экономия при досрочке", f"{mortgage_savings:,.2f} ₽"],
                        ["Накоплено (фикс. ставка)", f"{final_savings_standard:,.2f} ₽"],
                        ["Разница (фикс. ставка)", f"{difference_standard:,.2f} ₽"],
                    ], columns=["Параметр", "Значение"])
                    
                    if use_welcome_strategy:
                        extra_rows = pd.DataFrame([
                            ["Накоплено (активная стратегия)", f"{welcome_result['final_balance']:,.2f} ₽"],
                            ["Доп. доход от стратегии", f"{welcome_result['final_balance'] - final_savings_standard:,.2f} ₽"],
                        ], columns=["Параметр", "Значение"])
                        results_df = pd.concat([results_df, extra_rows], ignore_index=True)
                    
                    results_df.to_excel(writer, sheet_name="Результаты", index=False)
                    
                    schedule_df = pd.DataFrame(payment_schedule)
                    schedule_df.to_excel(writer, sheet_name="График платежей", index=False)
                    
                    history_df = pd.DataFrame(history)
                    history_df.to_excel(writer, sheet_name="История накоплений", index=False)
                    
                    if use_welcome_strategy:
                        welcome_history_df = pd.DataFrame(welcome_result['history'])
                        welcome_history_df.to_excel(writer, sheet_name="История (активная)", index=False)
                
                output.seek(0)
                
                st.download_button(
                    label="💾 Скачать файл",
                    data=output,
                    file_name=f"mortgage_analysis_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )

else:
    # Начальный экран
    st.markdown("""
    <div class="info-box">
        <h3>👋 Добро пожаловать в Умный Советник по Ипотеке!</h3>
        <p>Этот инструмент поможет вам принять взвешенное решение: стоит ли гасить ипотеку досрочно или выгоднее копить на вкладе.</p>
        <p><strong>Как это работает:</strong><br>
        1. Введите параметры вашей ипотеки в боковой панели.<br>
        2. Укажите сумму, которую готовы ежемесячно направлять на досрочку или вклад.<br>
        3. Нажмите «Провести анализ» и получите подробную рекомендацию.</p>
        <p>Программа использует актуальные рыночные ставки от ЦБ РФ и математически точные расчёты.</p>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("### 📋 Ваши текущие параметры (предзаполнены)")
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Остаток долга", "5,24 млн ₽")
    with col2:
        st.metric("Ставка", "1,5%")
    with col3:
        st.metric("Срок", "~16 лет")
    with col4:
        st.metric("Платёж", "30,3 тыс ₽")


# ----------------------------------------------------------------------
# ПОДВАЛ
# ----------------------------------------------------------------------

st.markdown("---")
st.markdown("""
<div class="footer">
    <p>Умный Советник по Ипотеке v2.0 | Данные предоставлены ЦБ РФ | {}</p>
</div>
""".format(datetime.now().year), unsafe_allow_html=True)