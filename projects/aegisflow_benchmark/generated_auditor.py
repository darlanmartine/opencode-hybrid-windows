def audit_cashflow(items: list[dict]) -> dict:
    total_value = sum(item['valor_total'] for item in items)
    number_of_installments = sum(item['numero_parcelas'] for item in items)
    average_installment = total_value / number_of_installments if number_of_installments > 0 else 0
    return {
        'total_value': total_value,
        'average_installment': average_installment
    }
