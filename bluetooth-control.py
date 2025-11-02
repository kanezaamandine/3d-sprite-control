"""
BluetoothController Module - Handles Bluetooth device discovery and communication
Ensures a constant connection and continuous data reception from the Bluetooth module.
"""

import asyncio
from bleak import BleakScanner, BleakClient
import threading
import time


class BluetoothController:
    def __init__(self, callback=None, char_uuid="00001101-0000-1000-8000-00805f9b34fb"):
        """
        Initialize the Bluetooth controller.

        Args:
            callback: Function to call when data is received (callback(data))
        """
        self.client = None
        self.device_address = None
        self.callback = callback
        self.loop = None
        self.thread = None
        self.connected = False
        self.char_uuid = char_uuid
        self.stop_flag = False
        print("✅ BluetoothController initialized")

    # ---------- DEVICE SCAN ----------
    async def scan_devices(self, timeout=5.0):
        print(f"🔍 Scanning for Bluetooth devices ({timeout}s)...")
        devices = await BleakScanner.discover(timeout=timeout)
        for i, d in enumerate(devices):
            print(f"  {i + 1}. {d.name or 'Unknown'} ({d.address})")
        return devices

    def scan_sync(self, timeout=5.0):
        loop = asyncio.new_event_loop()
        result = loop.run_until_complete(self.scan_devices(timeout))
        loop.close()
        return result

    # ---------- CONNECTION HANDLING ----------
    async def _connect_async(self, address):
        while not self.stop_flag:
            try:
                print(f"🔌 Connecting to {address} ...")
                self.client = BleakClient(address)
                await self.client.connect()
                if self.client.is_connected:
                    self.connected = True
                    self.device_address = address
                    print(f"✅ Connected to {address}")

                    if self.callback:
                        await self.client.start_notify(self.char_uuid, self._notification_handler)

                    # Keep alive
                    while self.client.is_connected and not self.stop_flag:
                        await asyncio.sleep(1)

                    print("⚠️ Disconnected. Attempting to reconnect...")
                    self.connected = False
                else:
                    print("❌ Connection failed. Retrying in 3s...")
                    await asyncio.sleep(3)
            except Exception as e:
                print(f"[Error] Connection error: {e}")
                self.connected = False
                await asyncio.sleep(3)

    def connect_sync(self, address):
        """Run the async connection loop in a background thread (auto-reconnect)."""
        self.stop_flag = False
        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(
            target=self._run_loop, args=(address,), daemon=True
        )
        self.thread.start()

    def _run_loop(self, address):
        asyncio.set_event_loop(self.loop)
        self.loop.run_until_complete(self._connect_async(address))

    # ---------- DATA HANDLING ----------
    def _notification_handler(self, sender, data):
        """Handle incoming Bluetooth data."""
        try:
            message = data.decode("utf-8").strip()
            print(f"📥 Received: {message}")
            if self.callback:
                self.callback(message)
        except Exception as e:
            print(f"[Error] Notification handler: {e}")

    async def send_data(self, data):
        """Send data asynchronously."""
        if not self.client or not self.connected:
            print("❌ Not connected to any device.")
            return False
        try:
            await self.client.write_gatt_char(self.char_uuid, data.encode("utf-8"))
            print(f"📤 Sent: {data}")
            return True
        except Exception as e:
            print(f"[Error] Sending data: {e}")
            return False

    def send_sync(self, data):
        """Synchronous wrapper for send_data."""
        if not self.loop:
            return False
        future = asyncio.run_coroutine_threadsafe(self.send_data(data), self.loop)
        return future.result(timeout=2.0)

    # ---------- DISCONNECTION ----------
    async def disconnect(self):
        """Disconnect cleanly."""
        self.stop_flag = True
        if self.client and self.client.is_connected:
            await self.client.disconnect()
            self.connected = False
            print("🔴 Disconnected cleanly")

    def disconnect_sync(self):
        """Synchronous disconnect."""
        if self.loop:
            future = asyncio.run_coroutine_threadsafe(self.disconnect(), self.loop)
            future.result(timeout=2.0)
            self.loop.call_soon_threadsafe(self.loop.stop)
            if self.thread:
                self.thread.join(timeout=3.0)
            print("🛑 BluetoothController stopped.")


# ---------- SIMPLE TEST ----------
if __name__ == "__main__":
    def on_data(data):
        print(f"[CALLBACK] {data}")

    bt = BluetoothController(callback=on_data)
    devices = bt.scan_sync(5)
    if devices:
        # Change to your HC-05 address
        address = devices[0].address
        bt.connect_sync(address)
        print(f"🔁 Constant connection loop running for {address}")

        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\nExiting...")
            bt.disconnect_sync()