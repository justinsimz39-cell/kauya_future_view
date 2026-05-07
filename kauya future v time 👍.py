from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.spinner import Spinner
from kivy.uix.scrollview import ScrollView
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle
import math


class RiskApp(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'vertical'
        self.padding = 20
        self.spacing = 18

        with self.canvas.before:
            Color(0.04, 0.04, 0.12, 1)
            self.rect = Rectangle(size=self.size, pos=self.pos)
        self.bind(size=self._update_rect, pos=self._update_rect)

        Window.softinput_mode = 'below_target'

        # Header
        header = BoxLayout(orientation='vertical', size_hint_y=None, height=100)
        title = Label(text="KAUYA FUTURE VIEW", font_size=32, bold=True, color=(0.1, 0.75, 1, 1), height=55)
        subtitle = Label(text="Risk Assessment & Predictive Growth Analyzer", font_size=14, color=(0.8, 0.8, 0.95, 1), italic=True, height=40)
        header.add_widget(title)
        header.add_widget(subtitle)
        self.add_widget(header)

        main_scroll = ScrollView(size_hint=(1, 1), do_scroll_x=False)
        main_layout = BoxLayout(orientation='vertical', spacing=16, padding=10, size_hint_y=None)
        main_layout.bind(minimum_height=main_layout.setter('height'))

        self.inputs = {}
        fields = [
            ("Institution Name:", "e.g. Southern Water Company"),
            ("Current Value (xn):", "e.g. 850"),
            ("Capacity / Threshold (C):", "e.g. 2500"),
            ("Weight a (Growth):", "0.45"),
            ("Weight b (Utilization):", "0.55"),
            ("Losses Percentage (%):", "5.0")
        ]

        for label_text, hint in fields:
            lbl = Label(text=label_text, bold=True, size_hint_y=None, height=42)
            inp = TextInput(multiline=False, input_filter='float' if any(k in label_text for k in ["Weight","Losses","Value","Capacity"]) else None,
                           hint_text=hint, size_hint_y=None, height=55, font_size=18)
            if hint and (hint[0].isdigit() or "." in hint):
                inp.text = hint
            main_layout.add_widget(lbl)
            main_layout.add_widget(inp)
            self.inputs[label_text] = inp

        # Data Interval
        interval_box = BoxLayout(orientation='horizontal', size_hint_y=None, height=60, spacing=10)
        interval_box.add_widget(Label(text="Data Interval:", bold=True, size_hint_x=0.45))
        self.interval_spinner = Spinner(text="Monthly", values=("Daily", "Weekly", "Monthly", "Quarterly", "Yearly"), height=50)
        interval_box.add_widget(self.interval_spinner)
        main_layout.add_widget(interval_box)

        # Detection Mode
        mode_box = BoxLayout(orientation='horizontal', size_hint_y=None, height=60, spacing=10)
        mode_box.add_widget(Label(text="Detection Mode:", bold=True, size_hint_x=0.45))
        self.mode = Spinner(text="Auto Detect", values=("Auto Detect", "Force AP", "Force GP"), height=50)
        mode_box.add_widget(self.mode)
        main_layout.add_widget(mode_box)

        # Historical Values
        main_layout.add_widget(Label(text="Historical Values (Oldest → Newest)", bold=True, size_hint_y=None, height=40))
        self.history = TextInput(multiline=True, hint_text="450\n520\n610\n720\n850", size_hint_y=None, height=180, font_size=17)
        main_layout.add_widget(self.history)

        main_scroll.add_widget(main_layout)
        self.add_widget(main_scroll)

        self.calc_btn = Button(text="ANALYZE & PREDICT", size_hint_y=None, height=78, font_size=20, bold=True, background_color=(0.1, 0.65, 0.95, 1))
        self.calc_btn.bind(on_press=self.calculate)
        self.add_widget(self.calc_btn)

        self.result = Label(text="Enter values and tap ANALYZE & PREDICT", markup=True, halign='left', valign='top', font_size=16.5, size_hint_y=None, height=520, padding=(15, 20))
        self.result.bind(size=self.result.setter('text_size'))
        self.add_widget(self.result)

    def _update_rect(self, instance, value):
        self.rect.size = instance.size
        self.rect.pos = instance.pos

    def get_average_d_and_r(self, values):
        if len(values) < 2:
            return None, None
        diffs = [values[i+1] - values[i] for i in range(len(values)-1)]
        ratios = [values[i+1]/values[i] for i in range(len(values)-1) if values[i] != 0]
        return sum(diffs)/len(diffs), sum(ratios)/len(ratios) if ratios else 1.0

    def periods_to_real_time(self, remaining_periods, interval):
        if remaining_periods is None or remaining_periods <= 0:
            return "N/A"

        multipliers = {"Daily": 1, "Weekly": 7, "Monthly": 30.4375, "Quarterly": 91.3125, "Yearly": 365.25}
        days = remaining_periods * multipliers.get(interval, 30.4375)

        if days < 45:
            return f"{days:.1f} days"
        elif days < 730:
            return f"{days/30.4375:.1f} months"
        else:
            return f"{days/365.25:.1f} years"

    def calculate(self, instance):
        try:
            institution = self.inputs["Institution Name:"].text.strip() or "the system"
            xn = float(self.inputs["Current Value (xn):"].text or 0)
            C = float(self.inputs["Capacity / Threshold (C):"].text or 0)
            a_weight = float(self.inputs["Weight a (Growth):"].text or 0)
            b_weight = float(self.inputs["Weight b (Utilization):"].text or 0)
            losses = float(self.inputs["Losses Percentage (%):"].text or 0)

            if C <= 0 or xn <= 0:
                raise ValueError("Current Value and Capacity must be > 0")

            percent_util = (xn / C) * 100
            interval = self.interval_spinner.text

            hist_text = self.history.text.strip()
            values = [float(x.strip()) for x in hist_text.splitlines() if x.strip()]

            n = len(values)  # total number of terms so far
            a = values[0] if values else xn   # first term

            mode = self.mode.text
            avg_d, avg_r = self.get_average_d_and_r(values)

            use_gp = (mode == "Force GP") or (len(values) < 3)
            model_name = "GP" if use_gp else "AP"

            time_periods = None

            if use_gp:
                r = avg_r if avg_r and avg_r > 0 else 1.08
                if r <= 1:
                    r = 1.005
                # GP Formula as requested
                RI = a_weight * (r - 1) + b_weight * (xn / C)
                if r > 1:
                    inside = (C * (r - 1) / a) + 1
                    if inside > 0:
                        t1 = math.log(inside) / math.log(r)
                        time_periods = t1 - n
            else:
                d = avg_d if avg_d is not None else (C - xn)/10
                if d <= 0:
                    d = 1.0
                RI = a_weight * (d / C) + b_weight * (xn / C)
                # AP Formula as requested
                if d > 0:
                    temp = (a - d/2)
                    discriminant = temp**2 + 2 * C * d   # assuming 's' was d or typo
                    t1 = (-temp + math.sqrt(discriminant)) / d
                    time_periods = t1 - n

            RI_percent = RI * 100
            total_risk_index = max(0, RI_percent - losses)

            color_code, emoji, interp = self.get_interpretation(total_risk_index, institution)
            time_str = self.periods_to_real_time(time_periods, interval)

            self.result.text = (
                f"[b][size=20]Utilization: {percent_util:.1f}%[/size][/b]\n\n"
                f"Base RI: {RI_percent:.2f}% | Losses: {losses:.1f}%\n"
                f"[b][size=21]Final Risk Index: {total_risk_index:.2f}%[/size][/b] [color={color_code}]{emoji}[/color]\n\n"
                f"[b]Model:[/b] {model_name} | [b]Interval:[/b] {interval} | [b]Terms so far:[/b] {n}\n"
                f"[b]Time to Threshold:[/b] {time_str}\n\n"
                f"[color={color_code}][b]=== INTERPRETATION & PROFESSIONAL RECOMMENDATIONS ===[/b]\n"
                f"{interp}[/color]"
            )

        except Exception as e:
            self.result.text = f"[color=#FF5252]Error: {str(e)}\nPlease check inputs (especially historical data).[/color]"

    def get_interpretation(self, total_ri, institution="the system"):
        if total_ri < 30:
            color = "#4CAF50"; emoji = "🟢 LOW"
            text = f"[b]Status:[/b] {institution} is operating comfortably."
        elif total_ri < 60:
            color = "#FF9800"; emoji = "🟡 MODERATE"
            text = f"[b]Status:[/b] {institution} showing increasing pressure."
        elif total_ri < 80:
            color = "#FF5722"; emoji = "🟠 HIGH"
            text = f"[b]Status:[/b] {institution} approaching critical levels."
        elif total_ri < 100:
            color = "#F44336"; emoji = "🔴 CRITICAL"
            text = f"[b]Status:[/b] {institution} at high risk of overload."
        else:
            color = "#B71C1C"; emoji = "⚫ FAILURE"
            text = f"[b]Status:[/b] {institution} has exceeded safe capacity."

        text += "\n\n[b]Recommended Actions:[/b]\n• Accelerate capacity expansion\n• Implement control measures\n• Engage stakeholders"
        return color, emoji, text


class MyApp(App):
    def build(self):
        Window.clearcolor = (0.04, 0.04, 0.12, 1)
        return RiskApp()


if __name__ == '__main__':
    MyApp().run()