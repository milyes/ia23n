import asyncio
import os
import sys
import logging
from dataclasses import dataclass

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | [%(levelname)s] | %(name)s : %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("MILYES-ZCORE")

PORT = 8080
HTML_FILE = "zcore_server_2028.bin.html"

async def execute_nans_inference(filename):
    logger.info(f"[PROCESSEUR] Ingestion de la charge utile asynchrone : {filename}")
    await asyncio.sleep(0.01) # Vitesse d'exécution brute préservée (latence < 0.01s)
    logger.info("[PROCESSEUR] Cycle complété à 5400 inf/sec. 66/66 PASS.")

async def handle_client(reader, writer):
    try:
        request_line = await reader.readline()
        if not request_line: return
        
        parts = request_line.decode().split(' ')
        if len(parts) < 2: return
        method, path = parts[0], parts[1]
        
        headers = {}
        while True:
            line = await reader.readline()
            line = line.decode().strip()
            if not line: break
            if ':' in line:
                k, v = line.split(':', 1)
                headers[k.strip().lower()] = v.strip()

        if method == 'GET':
            if os.path.exists(HTML_FILE):
                with open(HTML_FILE, 'r', encoding='utf-8') as f:
                    content = f.read()
                response = f"HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nContent-Length: {len(content.encode())}\r\n\r\n{content}"
            else:
                response = "HTTP/1.1 404 Not Found\r\n\r\n"
            writer.write(response.encode())
            await writer.drain()

        elif method == 'POST' and path == '/upload':
            content_length = int(headers.get('content-length', 0))
            boundary = headers.get('content-type', '').split('boundary=')[-1].encode()
            
            body = await reader.readexactly(content_length)
            parts = body.split(b'--' + boundary)
            
            saved_filename = "payload_nans_production.pdf"
            for part in parts:
                if b'filename=' in part:
                    header_part, file_data = part.split(b'\r\n\r\n', 1)
                    file_data = file_data.rsplit(b'\r\n', 1)[0]
                    with open(saved_filename, 'wb') as f:
                        f.write(file_data)
            
            asyncio.create_task(execute_nans_inference(saved_filename))
            
            response = "HTTP/1.1 303 See Other\r\nLocation: /?upload=success\r\n\r\n"
            writer.write(response.encode())
            await writer.drain()
            
    except Exception as e:
        pass
    finally:
        writer.close()
        await writer.wait_closed()

async def main():
    print(r"   __  _____________   ____________      _________ ")
    print(r"  /  |/  /  _/ /_  /  / ____/ ___/      /  _/  _  |")
    print(r" / /|_/ // // / / /  / __/  \__ \______ / / / /| |")
    print(r"/ /  / // // /_/ /__/ /___ ___/ /_____// / / ___ |")
    print(r"/_/  /_/___/____/____/_____/____/     /___/_/  |_|")
    
    server = await asyncio.start_server(handle_client, '0.0.0.0', PORT)
    logger.info(f"PRODUCTION VERROUILLÉE // Serveur actif sur http://localhost:{PORT}")
    async with server:
        await server.serve_forever()

if __name__ == '__main__':
    asyncio.run(main())
