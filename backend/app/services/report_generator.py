class ReportGenerator:
    async def generate_json(self, data: dict):
        return data

    async def generate_pdf(self, data: dict):
        # Logic to generate PDF
        return b""

report_generator = ReportGenerator()
