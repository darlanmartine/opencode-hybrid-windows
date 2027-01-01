# Auto-built by Strata Autonomous Daemon | Cycle #15
class ROICalculatorB2B:
    def __init__(self, initial_investment, monthly_savings, monthly_cost):
        self.initial_investment = initial_investment
        self.monthly_savings = monthly_savings
        self.monthly_cost = monthly_cost

    def calculate_monthly_economy(self):
        return self.monthly_savings - self.monthly_cost

    def calculate_payback_period(self):
        if self.monthly_savings <= self.monthly_cost:
            return None
        return self.initial_investment / self.calculate_monthly_economy()

if __name__ == "__main__":
    calculator = ROICalculatorB2B(10000, 1500, 500)
    assert calculator.calculate_monthly_economy() == 1000
    assert calculator.calculate_payback_period() == 10.0
