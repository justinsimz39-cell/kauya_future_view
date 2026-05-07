from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label

class KauyaApp(App):
    def build(self):
        # This sets up the look of your app
        layout = BoxLayout(orientation='vertical', padding=20)
        self.label = Label(text="Kauya Future View\nPredictive Analysis Ready", font_size='20sp')
        
        # This adds the button you'll tap to run your logic
        btn = Button(text="Run Risk Assessment", size_hint=(1, 0.2))
        btn.bind(on_press=self.on_click)
        
        layout.add_widget(self.label)
        layout.add_widget(btn)
        return layout

    def on_click(self, instance):
        # This is where your analysis happens!
        self.label.text = "Analysis: Growth Trend is Stable"

if __name__ == '__main__':
    KauyaApp().run()
