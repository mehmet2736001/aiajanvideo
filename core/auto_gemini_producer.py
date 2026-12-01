#!/usr/bin/env python3
"""
Tam Otonom Gemini Veo 3 Video Üretici & PC Makro Motoru
- Antigravity Gemini sekmesini yönetir (Tek sekme, her sahne için yeni sohbet).
- Hanefî Fıkhı (%100 figürsüz: sıfır insan/yüz/el/canlı/melek/put) mimari/kozmik tefekkür promptları kullanır.
- Ekran görüntüsü döngüsüyle videonun tamamlanmasını bekler.
- "..." menüsünü ve "Videoyu indir" seçeneğini tıklayarak videoyu indirir.
- İndirilen videoyu E:\\aiajanvideo\\out\\ altına sahneler halinde kaydeder.
"""

import ctypes
import glob
import os
import subprocess
import time
from PIL import Image, ImageGrab
try:
    import pyperclip
except ImportError:
    pyperclip = None

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

VK_CONTROL = 0x11
VK_V = 0x56
VK_RETURN = 0x0D
VK_MENU = 0x12 # ALT
KEYEVENTF_KEYUP = 0x0002

def attach_desktop():
    hwinsta = user32.OpenWindowStationW('winsta0', False, 0x037F)
    if hwinsta:
        user32.SetProcessWindowStation(hwinsta)
    hdesk = user32.OpenDesktopW('default', 0, False, 0x01FF)
    if hdesk:
        user32.SetThreadDesktop(hdesk)
    return True

def click(x: int, y: int, delay: float = 0.1):
    user32.SetCursorPos(x, y)
    time.sleep(delay)
    user32.mouse_event(0x0002, 0, 0, 0, 0) # MOUSEEVENTF_LEFTDOWN
    time.sleep(0.05)
    user32.mouse_event(0x0004, 0, 0, 0, 0) # MOUSEEVENTF_LEFTUP
    time.sleep(delay)

def send_key_combo_ctrl_v():
    user32.keybd_event(VK_CONTROL, 0, 0, 0)
    time.sleep(0.05)
    user32.keybd_event(VK_V, 0, 0, 0)
    time.sleep(0.05)
    user32.keybd_event(VK_V, 0, KEYEVENTF_KEYUP, 0)
    time.sleep(0.05)
    user32.keybd_event(VK_CONTROL, 0, KEYEVENTF_KEYUP, 0)
    time.sleep(0.1)

def send_key_enter():
    user32.keybd_event(VK_RETURN, 0, 0, 0)
    time.sleep(0.05)
    user32.keybd_event(VK_RETURN, 0, KEYEVENTF_KEYUP, 0)
    time.sleep(0.1)

def copy_image_to_clipboard(image_path: str) -> bool:
    abs_path = os.path.abspath(image_path).replace("'", "''")
    ps_cmd = (
        f"Add-Type -AssemblyName System.Windows.Forms\n"
        f"Add-Type -AssemblyName System.Drawing\n"
        f"$img = [System.Drawing.Image]::FromFile('{abs_path}')\n"
        f"[System.Windows.Forms.Clipboard]::SetImage($img)\n"
    )
    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_cmd],
            capture_output=True,
            text=True,
            timeout=15,
        )
        return res.returncode == 0
    except subprocess.TimeoutExpired:
        return False

def grab_screen(output_path: str = None) -> Image.Image:
    attach_desktop()
    im = ImageGrab.grab()
    if output_path:
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        im.save(output_path, quality=85)
    return im

def find_gemini_window():
    """Finds the Antigravity window hosting Gemini."""
    attach_desktop()
    candidates = []
    def enum_cb(hwnd, lparam):
        if user32.IsWindowVisible(hwnd):
            length = user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buff = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buff, length + 1)
                val = buff.value
                if "aiajanvideo" in val or "antigravity" in val.lower():
                    candidates.append((hwnd, val))
        return True
    
    WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    user32.EnumWindows(WNDENUMPROC(enum_cb), 0)
    
    # Prioritize aiajanvideo
    candidates.sort(key=lambda x: 0 if "aiajanvideo" in x[1] else 1)
    if candidates:
        return candidates[0][0]
    return None

def activate_window(hwnd: int):
    attach_desktop()
    user32.keybd_event(VK_MENU, 0, 0, 0)
    time.sleep(0.05)
    user32.keybd_event(VK_MENU, 0, KEYEVENTF_KEYUP, 0)
    user32.ShowWindow(hwnd, 3) # SW_MAXIMIZE
    user32.BringWindowToTop(hwnd)
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.5)

def start_new_gemini_chat(hwnd: int):
    """Clicks 'Yeni sohbet' pen icon in Gemini header (1830, 180)."""
    activate_window(hwnd)
    print("[Gemini] Yeni sohbet başlatılıyor (Kalem ikonu: 1830, 180)...")
    click(1830, 180)
    time.sleep(2.5)

def submit_prompt_with_character(
    hwnd: int,
    prompt_text: str,
    image_path: str = "",
    verification_shot: str = "",
):
    activate_window(hwnd)
    
    # 1. Karakter görselini panoya al
    print(f"[Gemini] Karakter görseli panoya yükleniyor: {image_path}")
    if not copy_image_to_clipboard(image_path):
        raise RuntimeError("Karakter görseli panoya kopyalanamadı!")
    
    # 2. Gemini metin kutusuna tıkla (x=1400, y=905)
    print("[Gemini] Prompt kutusu odaklanıyor (1400, 905)...")
    click(1400, 905)
    time.sleep(0.3)
    
    # 3. Görseli yapıştır
    print("[Gemini] Görsel Ctrl+V ile yapıştırılıyor...")
    send_key_combo_ctrl_v()
    print("[Gemini] Görsel önizlemesinin yüklenmesi bekleniyor (4 sn)...")
    time.sleep(4.0)
    
    # 4. Sahne metin promptunu panoya al ve yapıştır
    print("[Gemini] Metin promptu panoya yüklenip yapıştırılıyor...")
    pyperclip.copy(prompt_text)
    send_key_combo_ctrl_v()
    time.sleep(1.0)
    
    # 5. Doğrulama ekran görüntüsü al
    grab_screen(verification_shot)
    print(f"[Gemini] Doğrulama ekran görüntüsü kaydedildi: {verification_shot}")
    
    # 6. Enter ile gönder
    print("[Gemini] Enter tuşuna basılıyor (Üretim başlatıldı)...")
    send_key_enter()
    time.sleep(2.0)

def wait_for_video_and_download(
    hwnd: int,
    downloads_dir: str = r"C:\Users\xd\Downloads",
    max_wait_seconds: int = 240,
    check_interval: int = 5
) -> str:
    """Monitors screen until video generation is complete, clicks download, and returns file path."""
    activate_window(hwnd)
    before_files = set(glob.glob(os.path.join(downloads_dir, "*.mp4")))
    print(f"[Gemini] Video üretimi takip ediliyor (Maks: {max_wait_seconds} sn)...")
    
    start_time = time.time()
    dots_pos = None
    
    # Videonun üretilmesi en az 20 saniye sürer, ilk 15 sn bekle
    time.sleep(15.0)
    
    while time.time() - start_time < max_wait_seconds:
        elapsed = int(time.time() - start_time)
        im = grab_screen()
        rgb = im.convert('RGB')
        
        # Ekranın sağ yarısında (Gemini paneli) aksiyon butonlarını ara (y: 650..950, x: 950..1400)
        pts = [(x, y) for y in range(650, 950) for x in range(950, 1400) if all(c > 200 for c in rgb.getpixel((x, y)))]
        
        # Eğer aksiyon butonları grubu (thumbs up, retry, dots) tespit edildiyse
        if len(pts) > 40:
            max_x = max(p[0] for p in pts)
            # Üç nokta ikonu en sağdaki buton
            cluster = [p for p in pts if p[0] > max_x - 40]
            if cluster:
                dots_x = (min(p[0] for p in cluster) + max(p[0] for p in cluster)) // 2
                dots_y = (min(p[1] for p in cluster) + max(p[1] for p in cluster)) // 2
                print(f"[Gemini] ✓ Video tamamlandı! Üç nokta tespit edildi: ({dots_x}, {dots_y}) - {elapsed} sn")
                dots_pos = (dots_x, dots_y)
                break
        
        print(f"   ... video üretimi devam ediyor ({elapsed} sn)")
        time.sleep(check_interval)
    
    if not dots_pos:
        print("[Gemini] Uyarı: Dinamik tespit bulunamadı, varsayılan (1170, 800) kullanılıyor...")
        dots_pos = (1170, 800)
    
    dots_x, dots_y = dots_pos
    
    # 1. Üç nokta ikonuna tıkla
    print(f"[Gemini] '...' menüsü açılıyor: ({dots_x}, {dots_y})...")
    click(dots_x, dots_y)
    time.sleep(1.0)
    
    # 2. 'Videoyu indir' seçeneği menünün 2. elemanı (yaklaşık 175px yukarıda, 50px sağda)
    dl_x = dots_x + 50
    dl_y = dots_y - 175
    print(f"[Gemini] 'Videoyu indir' seçeneğine tıklanıyor: ({dl_x}, {dl_y})...")
    click(dl_x, dl_y)
    time.sleep(2.0)
    
    # 3. Downloads klasöründeki yeni mp4 dosyasını bekle
    print(f"[Gemini] {downloads_dir} klasöründe yeni mp4 bekleniyor...")
    for _ in range(20):
        time.sleep(1.0)
        after_files = set(glob.glob(os.path.join(downloads_dir, "*.mp4")))
        new_files = after_files - before_files
        if new_files:
            downloaded = list(new_files)[0]
            print(f"[Gemini] ✓ YENİ VİDEO İNDİRİLDİ: {downloaded} ({os.path.getsize(downloaded)} bytes)")
            return downloaded
    
    # Eğer yeni dosya yakalanamadıysa en son mtime olan mp4'ü al
    all_mp4 = sorted(glob.glob(os.path.join(downloads_dir, "*.mp4")), key=os.path.getmtime, reverse=True)
    if all_mp4:
        print(f"[Gemini] En son indirilen dosya seçildi: {all_mp4[0]}")
        return all_mp4[0]
    return ""

def produce_scene(scene_num: int, prompt_text: str, out_dir: str = r"E:\aiajanvideo\cache\projeler\gunes-dogmadiginda") -> str:
    os.makedirs(out_dir, exist_ok=True)
    scene_dest = os.path.join(out_dir, f"veo_scene_{scene_num:02d}.mp4")
    
    print("\n==========================================")
    print(f"🎬 SAHNE {scene_num} ÜRETİMİ BAŞLADI")
    print("==========================================")
    
    hwnd = find_gemini_window()
    if not hwnd:
        raise RuntimeError("Antigravity / Gemini penceresi bulunamadı!")
    
    # 1. Yeni sohbet aç
    start_new_gemini_chat(hwnd)
    
    # 2. Karakter görseli ve promptu gönder
    shot_path = rf"C:\Users\xd\.gemini\antigravity\brain\40eeb9b3-ce04-4902-a14b-2d1fc63937e4\scene_{scene_num:02d}_submission.jpg"
    submit_prompt_with_character(hwnd, prompt_text, verification_shot=shot_path)
    
    # 3. Üretimi bekle ve indir
    downloaded = wait_for_video_and_download(hwnd)
    if downloaded and os.path.exists(downloaded):
        import shutil
        shutil.copy2(downloaded, scene_dest)
        print(f"[Başarılı] Sahne {scene_num} kaydedildi: {scene_dest} ({os.path.getsize(scene_dest)} bytes)")
        return scene_dest
    else:
        print(f"[Hata] Sahne {scene_num} indirilemedi!")
        return ""

if __name__ == "__main__":
    prompt_scene3 = (
        "9:16 vertical cinematic contemplation scene (Hanefî-compliant, strictly figureless: "
        "zero humans, zero faces, zero hands, zero animals, zero angels, zero idols):\n"
        "A serene pre-dawn stone courtyard in Mecca with carved ablaq arches and geometric brass latticework, "
        "warm golden dawn rays piercing gentle morning mist, soft rain droplets catching light above the horizon, "
        "reverent atmospheric depth and stillness."
    )
    res = produce_scene(3, prompt_scene3)
    print(f"\nSonuç: {res}")
