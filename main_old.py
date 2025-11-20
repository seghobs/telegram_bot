import sys
import asyncio
import random
import logging
from telethon import TelegramClient
from telethon.errors import (
    PeerFloodError,
    UserPrivacyRestrictedError,
    FloodWaitError,
    SessionPasswordNeededError,
    PhoneNumberInvalidError,
    ChatAdminRequiredError,
    ChannelPrivateError
)
from telethon.tl.functions.channels import InviteToChannelRequest
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.panel import Panel
from rich.logging import RichHandler
from rich.prompt import Prompt

logging.basicConfig(
    level="INFO",
    format="%(message)s",
    datefmt="[%X]",
    handlers=[RichHandler(rich_tracebacks=True, markup=True)]
)
log = logging.getLogger("rich")
console = Console()

class TelegramManager:
    def __init__(self):
        console.clear()
        console.print(Panel(
            "[bold yellow]TELEGRAM ÜYE YÖNETİCİSİ[/]\n"
            "[italic grey]Sabit 3 Saniye Bekleme Ayarlı[/]", 
            style="bold blue",
            subtitle="v1 - High Speed"
        ))
        
        try:
            console.print("[bold cyan]--- GİRİŞ BİLGİLERİ ---[/]")
            self.api_id = Prompt.ask("[bold green]API ID[/]")
            
            if not self.api_id.isdigit():
                 console.print("[bold red]HATA: API ID sadece rakamlardan oluşmalıdır![/]")
                 sys.exit(1)
            
            self.api_id = int(self.api_id)
            self.api_hash = Prompt.ask("[bold green]API HASH[/]")
            self.phone = Prompt.ask("[bold green]Telefon Numarası[/] (Örn: +905xxxxxxxxx)")
        except Exception as e:
            console.print(f"[bold red]Giriş verileri hatası: {e}[/]")
            sys.exit(1)

        self.client = TelegramClient(f'session_{self.api_id}', self.api_id, self.api_hash)

    async def giris_yap(self):
        """Gelişmiş giriş ve 2FA yönetimi"""
        console.print(Panel("[yellow]Telegram Sunucularına Bağlanılıyor...[/]", border_style="yellow"))
        
        await self.client.connect()
        
        if not await self.client.is_user_authorized():
            try:
                log.info("SMS Kodu Gönderiliyor...")
                await self.client.send_code_request(self.phone)
                
                try:
                    code = Prompt.ask("[bold yellow]Gelen SMS Kodunu Giriniz[/]")
                    await self.client.sign_in(self.phone, code)
                
                except SessionPasswordNeededError:
                    console.print("[bold red]⚠️ DİKKAT: Hesabınızda 2 Adımlı Doğrulama Var![/]")
                    password = Prompt.ask("[bold yellow]Lütfen 2FA Şifrenizi Giriniz[/]", password=True)
                    await self.client.sign_in(password=password)
            
            except PhoneNumberInvalidError:
                console.print("[bold red]HATA: Telefon numarası geçersiz formatta![/]")
                sys.exit(1)
            except Exception as e:
                console.print(f"[bold red]Giriş Hatası: {e}[/]")
                sys.exit(1)
        
        me = await self.client.get_me()
        console.print(Panel(f"[bold green]Giriş Başarılı![/]\nHoşgeldin: [cyan]{me.first_name}[/] ([dim]{me.username}[/])", border_style="green"))

    async def operasyon_baslat(self):
        """Üye çekme işlemleri"""
        console.print("\n[bold cyan]--- GRUP AYARLARI ---[/]")
        source_link = Prompt.ask("[bold blue]Kaynak Grup Linki[/]")
        target_link = Prompt.ask("[bold blue]Hedef Grup Linki[/]")

        try:
            log.info("Gruplar analiz ediliyor...")
            source_entity = await self.client.get_entity(source_link)
            target_entity = await self.client.get_entity(target_link)
        except Exception as e:
            console.print(f"[bold red]Grup bulma hatası: {e}[/]")
            return

        log.info(f"{source_link} üzerinden üye listesi isteniyor...")
        
        all_participants = []
        
        try:
            async for user in self.client.iter_participants(source_entity):
                if not user.bot and not user.deleted:
                    all_participants.append(user)

        except ChatAdminRequiredError:
            console.print(Panel(
                "[bold red]!!! YETKİ HATASI !!![/]\n\n"
                "Bu gruptan/kanaldan üye listesi çekilemiyor.\n"
                "1. Kanal (Channel) olabilir.\n"
                "2. Üye listesi gizli olabilir.",
                border_style="red"
            ))
            return
        except ChannelPrivateError:
             console.print(Panel("[bold red]HATA: Bu grup/kanal gizli ve siz üye değilsiniz.[/]", border_style="red"))
             return
        except Exception as e:
            console.print(f"[bold red]Beklenmedik Hata: {e}[/]")
            return
        
        if len(all_participants) == 0:
            console.print("[bold red]Hiçbir üye bulunamadı.[/]")
            return

        console.print(f"[bold green]{len(all_participants)} adet uygun kullanıcı bulundu.[/]")
        
        if not await self.onay_al(len(all_participants)):
            return

        await self.ekleme_dongusu(all_participants, target_entity)

    async def onay_al(self, count):
        onay = Prompt.ask(f"[bold yellow]{count} kişiyi eklemeyi onaylıyor musunuz?[/] (e/h)", choices=["e", "h", "E", "H"])
        return onay.lower() == "e"

    async def ekleme_dongusu(self, members, target_entity):
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            console=console
        ) as progress:
            task = progress.add_task("[cyan]Hızlı Ekleme Modu...", total=len(members))

            for user in members:
                try:
                    wait_time = 3  # BURADAKİ 3'Ü SİLİP İSTEDİĞİN RAKAMI YAZ
                    
                    log.info(f"İşleniyor: {user.first_name} ({user.id})")
                    
                    await self.client(InviteToChannelRequest(target_entity, [user]))
                    
                    log.info(f"[green]Eklendi.[/] {wait_time}s bekleniyor...")
                    progress.advance(task)
                    await asyncio.sleep(wait_time)

                except PeerFloodError:
                    console.print("\n[bold red on white]!!! SPAM TESPİT EDİLDİ !!![/]")
                    console.print("[red]3 Saniye aralık çok hızlı geldi ve Telegram sizi kısıtladı.[/]")
                    sys.exit(1)
                
                except UserPrivacyRestrictedError:
                    log.warning(f"ATLANDI: {user.first_name} (Gizlilik ayarı kapalı)")
                
                except FloodWaitError as e:
                    log.warning(f"Zorunlu Bekleme: {e.seconds} saniye...")
                    await asyncio.sleep(e.seconds)
                
                except Exception as e:
                    log.error(f"Hata: {e}")
                
                await asyncio.sleep(0.1)

if __name__ == "__main__":
    manager = TelegramManager()
    try:
        loop = asyncio.get_event_loop()
        loop.run_until_complete(manager.giris_yap())
        loop.run_until_complete(manager.operasyon_baslat())
    except KeyboardInterrupt:
        console.print("\n[bold red]Durduruldu.[/]")
    finally:
        try:
            loop.run_until_complete(manager.client.disconnect())
        except:
            pass