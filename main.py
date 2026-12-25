import os
from datetime import date

from kivy.animation import Animation
from kivy.app import App
from kivy.core.window import Window
from kivy.factory import Factory
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout

from store import Store

KV = """
<Flat@Button>:
    background_normal: ''
    background_down: ''
    background_color: 1, 1, 1, 1
    color: 0, 0, 0, 1
    size_hint_y: None
    height: dp(48)

<Card>:
    halign: 'left'
    valign: 'middle'
    text_size: self.width - dp(24), None
    height: dp(80)
    shorten: False
    canvas.after:
        Color:
            rgba: .8, .8, .8, 1
        Line:
            rectangle: self.x, self.y, self.width, self.height

<Root>:
    BoxLayout:
        orientation: 'vertical'
        canvas.before:
            Color:
                rgba: 1, 1, 1, 1
            Rectangle:
                pos: self.pos
                size: self.size
        BoxLayout:
            size_hint_y: None
            height: dp(56)
            Flat:
                size_hint_x: None
                width: dp(56)
                on_release: root.show_drawer()
                canvas.after:
                    Color:
                        rgba: 0, 0, 0, 1
                    Line:
                        points: self.x+dp(18), self.center_y+dp(6), self.right-dp(18), self.center_y+dp(6)
                    Line:
                        points: self.x+dp(18), self.center_y, self.right-dp(18), self.center_y
                    Line:
                        points: self.x+dp(18), self.center_y-dp(6), self.right-dp(18), self.center_y-dp(6)
            Label:
                id: title
                color: 0, 0, 0, 1
                font_size: '20sp'
                halign: 'left'
                valign: 'middle'
                text_size: self.size
        TextInput:
            id: editor
            font_size: '18sp'
            background_normal: ''
            background_active: ''
            background_color: 1, 1, 1, 1
            foreground_color: 0, 0, 0, 1
            cursor_color: 0, 0, 0, 1
            padding: dp(20), dp(8)
            on_text: root.edited(self.text)
    Button:
        id: scrim
        background_normal: ''
        background_color: 0, 0, 0, .3
        opacity: 0
        size_hint: None, None
        size: 0, 0
        on_release: root.hide_drawer()
    BoxLayout:
        id: drawer
        orientation: 'vertical'
        size_hint: .82, 1
        x: -root.width
        padding: dp(8)
        canvas.before:
            Color:
                rgba: 1, 1, 1, 1
            Rectangle:
                pos: self.pos
                size: self.size
        Flat:
            text: 'Today'
            on_release: root.open_page(date_today())
        BoxLayout:
            id: filters
            size_hint_y: None
            height: dp(48)
        ScrollView:
            BoxLayout:
                id: pages
                orientation: 'vertical'
                spacing: dp(8)
                size_hint_y: None
                height: self.minimum_height

#:set date_today __import__('datetime').date.today
"""


class Card(Button):
    pass


class Root(FloatLayout):
    def __init__(self, store, **kw):
        super().__init__(**kw)
        self.store = store
        self.mode = "All"
        self.collapsed = set()
        self.is_open = False
        self.loading = False
        self.today = date.today()
        self.open_page(self.today)

    def open_page(self, day):
        self.day = day
        self.loading = True  # don't save while filling the editor
        editor = self.ids.editor
        editor.text = self.store.get(day)
        editor.reset_undo()
        self.loading = False
        self.ids.title.text = f"{day:%A, %b} {day.day}"
        self.hide_drawer()

    def edited(self, text):
        if not self.loading:
            self.store.save(self.day, text)

    def show_drawer(self):
        self.ids.editor.focus = False
        self.is_open = True
        scrim = self.ids.scrim
        scrim.size, scrim.opacity = self.size, 1
        self.refresh()
        Animation(x=0, d=.2).start(self.ids.drawer)

    def hide_drawer(self):
        if self.is_open:
            self.is_open = False
            self.ids.scrim.size, self.ids.scrim.opacity = (0, 0), 0
            Animation(x=-self.width, d=.2).start(self.ids.drawer)

    def set_mode(self, mode):
        self.mode = mode
        self.refresh()

    def toggle(self, group):
        self.collapsed ^= {group}
        self.refresh()

    def refresh(self):
        flat = Factory.Flat
        filters, pages = self.ids.filters, self.ids.pages
        filters.clear_widgets()
        pages.clear_widgets()
        for mode in ("All", "Weeks", "Months", "Years"):
            filters.add_widget(flat(text=mode, bold=mode == self.mode,
                                    on_release=lambda _, m=mode: self.set_mode(m)))
        for group, items in self.store.groups(self.mode).items():
            closed = group in self.collapsed
            if group:
                pages.add_widget(flat(text=f"{'+' if closed else '-'}  {group}", bold=True,
                                      on_release=lambda _, g=group: self.toggle(g)))
            if closed:
                continue
            for day, text in items:
                snippet = " ".join(text.split())
                if len(snippet) > 32:
                    snippet = snippet[:32] + "..."
                card = Card(text=f"{day:%a, %b} {day.day}, {day.year}\n{snippet}",
                            color=(0, 0, 0, 1), size_hint_y=None,
                            background_normal="", background_down="",
                            background_color=(1, 1, 1, 1))
                card.bind(on_release=lambda _, d=day: self.open_page(d))
                pages.add_widget(card)


class CaliApp(App):
    title = "CaliNotes"

    def build(self):
        Window.clearcolor = (1, 1, 1, 1)
        Window.softinput_mode = "below_target"
        Window.bind(on_keyboard=self.on_key)
        Builder.load_string(KV)
        return Root(Store(os.path.join(self.user_data_dir, "cali.db")))

    def on_key(self, _window, key, *args):
        if key == 27 and self.root.is_open:  # Android back button
            self.root.hide_drawer()
            return True
        return False

    def on_pause(self):
        return True

    def on_resume(self):
        now = date.today()
        if self.root.day == self.root.today:
            self.root.open_page(now)
        self.root.today = now


if __name__ == "__main__":
    CaliApp().run()
