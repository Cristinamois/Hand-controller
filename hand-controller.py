import cv2
import mediapipe as mp
import pyautogui
import math
import numpy as np
import tkinter as tk
from threading import Thread
import webbrowser
import os
import time

# --- CLASSE MENU HUD ---
class OverlayMenu:
    def __init__(self):
        self.root = tk.Tk()
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-transparentcolor", "#000001") 
        self.root.configure(bg='#000001') 
        self.size = 400
        self.root.geometry(f"{self.size}x{self.size}")
        self.canvas = tk.Canvas(self.root, width=self.size, height=self.size, bg="#000001", highlightthickness=0)
        self.canvas.pack()
        self.is_visible, self.anchor_x, self.anchor_y = False, 0, 0
        self.root.withdraw()

    def update_menu(self, mouse_x, mouse_y):
        self.root.geometry(f"{self.size}x{self.size}+{int(self.anchor_x-self.size/2)}+{int(self.anchor_y-self.size/2)}")
        if not self.is_visible:
            self.root.deiconify()
            self.is_visible = True
        
        self.canvas.delete("all")
        center = self.size / 2
        diff_x, diff_y = mouse_x - self.anchor_x, mouse_y - self.anchor_y
        dist = math.hypot(diff_x, diff_y)
        threshold = 80
        
        self.canvas.create_oval(center-110, center-110, center+110, center+110, fill="#111111", outline="#333333", stipple="gray25")

        options = [
            {"name": "BROWSER", "pos": (center, center-100), "active": diff_y < -threshold and abs(diff_x) < abs(diff_y)},
            {"name": "FILES", "pos": (center-120, center), "active": diff_x < -threshold and abs(diff_y) < abs(diff_x)},
            {"name": "MEDIA", "pos": (center+120, center), "active": diff_x > threshold and abs(diff_y) < abs(diff_x)},
            {"name": "CLOSE", "pos": (center, center+100), "active": diff_y > threshold and abs(diff_x) < abs(diff_y)}
        ]

        if dist > 20:
            color = "white" if dist > threshold else "#666666"
            self.canvas.create_line(center, center, center + (diff_x*0.4), center + (diff_y*0.4), fill=color, width=2, arrow=tk.LAST)

        selected = None
        for opt in options:
            if opt["active"]:
                self.canvas.create_oval(opt["pos"][0]-60, opt["pos"][1]-20, opt["pos"][0]+60, opt["pos"][1]+20, outline="white", width=2)
                color, font = "white", ("Segoe UI", 13, "bold")
                selected = opt["name"]
            else:
                color, font = "#A0A0A0", ("Segoe UI Semilight", 11)
            self.canvas.create_text(opt["pos"], text=opt["name"], fill=color, font=font)
        
        self.root.update()
        return selected

    def hide(self):
        if self.is_visible:
            self.root.withdraw()
            self.is_visible = False

menu = OverlayMenu()
def run_tk(): menu.root.mainloop()
Thread(target=run_tk, daemon=True).start()

# --- LOGIQUE  ---
pyautogui.PAUSE = 0
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=2, min_detection_confidence=0.7)
cap = cv2.VideoCapture(0)
screen_w, screen_h = pyautogui.size()

menu_active, last_selected = False, None
plocX, plocY = 0, 0

while cap.isOpened():
    success, img = cap.read()
    if not success: break
    img = cv2.flip(img, 1)
    results = hands.process(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    
    current_menu_trigger = False
    mx, my = pyautogui.position()

    if results.multi_hand_landmarks:
        for i, hand_lms in enumerate(results.multi_hand_landmarks):
            label = results.multi_handedness[i].classification[0].label
            lm = hand_lms.landmark

            if label == "Left":
                fingers = sum([lm[tip].y < lm[tip-2].y for tip in [8, 12, 16, 20]])
                if fingers >= 3:
                    current_menu_trigger = True
                    if not menu_active:
                        menu.anchor_x, menu.anchor_y = mx, my
                        menu_active = True
                    last_selected = menu.update_menu(mx, my)

            if label == "Right":
                ix, iy = np.interp(lm[8].x, (0.1, 0.9), (0, screen_w)), np.interp(lm[8].y, (0.1, 0.9), (0, screen_h))
                clocX = plocX + (ix - plocX) / 5
                clocY = plocY + (iy - plocY) / 5
                pyautogui.moveTo(clocX, clocY)
                plocX, plocY = clocX, clocY

    # --- DECLENCHEUR RELACHEMENT ---
    if menu_active and not current_menu_trigger:
        if last_selected:
            print(f"Action : {last_selected}")
            if last_selected == "BROWSER": webbrowser.open("https://www.google.com")
            elif last_selected == "FILES": os.startfile("explorer.exe")
            elif last_selected == "MEDIA": webbrowser.open("https://www.youtube.com")
            elif last_selected == "CLOSE": pass # Juste fermer le menu
        menu.hide()
        menu_active = False
        last_selected = None

    cv2.imshow("IA HUD Control", img)
    if cv2.waitKey(1) & 0xFF == ord('q'): break

cap.release()
cv2.destroyAllWindows()

menu = OverlayMenu()
def run_tk(): menu.root.mainloop()
Thread(target=run_tk, daemon=True).start()

# --- CONFIG ---
pyautogui.PAUSE = 0
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=2, min_detection_confidence=0.7, min_tracking_confidence=0.7)
cap = cv2.VideoCapture(0)
screen_w, screen_h = pyautogui.size()

plocX, plocY = 0, 0
pScrollY, pVolY = 0, 0
is_dragging, menu_was_open = False, False
last_action_time = 0

while cap.isOpened():
    success, img = cap.read()
    if not success: break
    img = cv2.flip(img, 1)
    h, w, _ = img.shape
    results = hands.process(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    
    menu_triggered = False
    current_option = None
    mx, my = pyautogui.position()

    if results.multi_hand_landmarks:
        for i, hand_landmarks in enumerate(results.multi_hand_landmarks):
            label = results.multi_handedness[i].classification[0].label
            lm = hand_landmarks.landmark

            # --- MAIN GAUCHE MENU ---
            if label == "Left":
                fingers = sum([lm[tip].y < lm[tip-2].y for tip in [8, 12, 16, 20]])
                if fingers >= 3:
                    menu_triggered = True
                    if not menu_was_open:
                        menu.anchor_x, menu.anchor_y = mx, my
                        menu_was_open = True
                    current_option = menu.update_menu(mx, my)

            # --- MAIN DROITE GESTES COMPLETS ---
            if label == "Right":
                t, idx, m, a = lm[4], lm[8], lm[12], lm[16]
      
                d_scroll = math.hypot(idx.x - m.x, idx.y - m.y) 
                d_clic_g = math.hypot(idx.x - t.x, idx.y - t.y)   
                d_clic_d = math.hypot(m.x - t.x, m.y - t.y)
                d_vol = math.hypot(a.x - t.x, a.y - t.y)

                # 1. SCROLL (Index + Majeur collés)
                if d_scroll < 0.04:
                    if pScrollY != 0: pyautogui.scroll(int((pScrollY - idx.y*h) * 10))
                    pScrollY = idx.y*h
                    cv2.putText(img, "SCROLL", (w-150, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,0,0), 2)
                
                # 2. VOLume (Pouce + Annulaire)
                elif d_vol < 0.04:
                    if pVolY != 0:
                        diff = pVolY - a.y*h
                        if abs(diff) > 15:
                            pyautogui.press("volumeup" if diff > 0 else "volumedown")
                            pVolY = a.y*h
                    else: pVolY = a.y*h
                    cv2.putText(img, "VOLUME", (w-150, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,0), 2)

                # 3. SOURIS + CLICS
                else:
                    pScrollY, pVolY = 0, 0
                    # Déplacement fluide
                    ix, iy = np.interp(idx.x, (0.1, 0.9), (0, screen_w)), np.interp(idx.y, (0.1, 0.9), (0, screen_h))
                    clocX = plocX + (ix - plocX) / 5
                    clocY = plocY + (iy - plocY) / 5
                    pyautogui.moveTo(clocX, clocY)
                    plocX, plocY = clocX, clocY

                    # Clic Droit (Pouce + Majeur)
                    if d_clic_d < 0.04:
                        if time.time() - last_action_time > 0.5:
                            pyautogui.click(button='right')
                            last_action_time = time.time()
                    
                    # Clic Gauche / Drag / Menu Validation
                    if d_clic_g < 0.04:
                        if menu_triggered and current_option and (time.time() - last_action_time > 1.5):
                            if current_option == "GOOGLE": webbrowser.open("https://www.google.com")
                            elif current_option == "EXPLORATEUR": os.startfile("explorer.exe")
                            elif current_option == "NOTES": os.system("notepad.exe")
                            last_action_time = time.time()
                        elif not is_dragging:
                            pyautogui.mouseDown(); is_dragging = True
                    else:
                        if is_dragging:
                            pyautogui.mouseUp(); is_dragging = False

    if not menu_triggered:
        menu.hide()
        menu_was_open = False

    cv2.imshow("Ultimate Dual-Hand Control", img)
    if cv2.waitKey(1) & 0xFF == ord('q'): break

cap.release()
cv2.destroyAllWindows()
