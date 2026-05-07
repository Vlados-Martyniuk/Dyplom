import subprocess
import sys
import time
import webbrowser

def main():
    print("🚗 Запуск AutoPrice...")

    backend = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "backend.main:app", "--reload", "--port", "8000"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    print("Backend запущено: http://localhost:8000")

    time.sleep(2)

    frontend = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "frontend/app.py",
         "--server.port", "8501",
         "--server.headless", "true"],
    )
    print("Frontend запущено: http://localhost:8501")

    time.sleep(2)
    webbrowser.open("http://localhost:8501")

    print("\n Для зупинки натисни Ctrl+C\n")

    try:
        backend.wait()
    except KeyboardInterrupt:
        backend.terminate()
        frontend.terminate()
        print("Код зупинено.")

if __name__ == "__main__":
    main()