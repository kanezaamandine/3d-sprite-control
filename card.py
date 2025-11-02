"""
Main Program - Integrates 3D car rendering with Bluetooth and Joystick control
Author: AI Assistant
Date: 2025
"""

# Suppress warnings
import warnings

warnings.filterwarnings("ignore", category=UserWarning, module="vpython")
warnings.filterwarnings("ignore", category=UserWarning, module="pygame")

from vpython import *
from car3d import Car3D
from bluetooth_controller import BluetoothController, CommandParser
from joystick_controller import JoystickController, GamepadButtons
import time
import sys


class CarControlSystem:
    """
    Main system that integrates 3D rendering, Bluetooth, and Joystick control.
    """

    def __init__(self):
        """Initialize the car control system."""
        print("=" * 50)
        print("3D Car Control System")
        print("=" * 50)

        # Setup 3D scene
        self._setup_scene()

        # Create the 3D car
        print("\nInitializing 3D car...")
        self.car = Car3D(initial_pos=vector(0, 0, 0))

        # Initialize controllers
        print("\nInitializing Joystick controller...")
        self.joystick = JoystickController()

        print("\nInitializing Bluetooth controller...")
        self.bluetooth = BluetoothController(callback=self._bluetooth_callback)

        # Control state
        self.keyboard_controls_enabled = True
        self.running = True
        self.show_hud = True

        # Create HUD elements
        self._create_hud()

        # Print controls
        self._print_controls()

    def _setup_scene(self):
        """Setup the VPython 3D scene."""
        # Configure scene
        scene.title = "🚗 3D Car Controller - Press W/A/S/D or use Joystick"
        scene.width = 1200
        scene.height = 800
        scene.background = color.white
        scene.forward = vector(0, -0.3, -1)
        scene.up = vector(0, 1, 0)
        scene.range = 15

        # Important: Wait for browser to connect
        print("\n" + "=" * 50)
        print("🌐 VPython is opening in your web browser...")
        print("If browser doesn't open automatically, check console for URL")
        print("=" * 50 + "\n")

        # Add ground plane
        self.ground = box(
            pos=vector(0, -1, 0),
            length=100,
            height=0.1,
            width=100,
            color=color.green,
            opacity=0.5
        )

        # Add grid lines for reference
        for i in range(-50, 51, 10):
            if i != 0:
                # Lines parallel to x-axis
                curve(
                    pos=[vector(-50, -0.95, i), vector(50, -0.95, i)],
                    color=color.gray(0.7),
                    radius=0.05
                )
                # Lines parallel to z-axis
                curve(
                    pos=[vector(i, -0.95, -50), vector(i, -0.95, 50)],
                    color=color.gray(0.7),
                    radius=0.05
                )

    def _create_hud(self):
        """Create heads-up display elements."""
        self.hud_text = label(
            pos=vector(0, 10, 0),
            text="",
            height=12,
            color=color.black,
            background=color.white,
            opacity=0.8,
            box=True,
            line=False
        )

    def _update_hud(self):
        """Update HUD display with current status."""
        if not self.show_hud:
            self.hud_text.visible = False
            return

        self.hud_text.visible = True

        # Build status text
        speed = self.car.get_speed()
        pos = self.car.get_position()

        status_lines = [
            f"Speed: {abs(speed):.2f} m/s",
            f"Position: ({pos.x:.1f}, {pos.z:.1f})",
            "",
            f"Joystick: {'Connected' if self.joystick.is_connected() else 'Disconnected'}",
            f"Bluetooth: {'Connected' if self.bluetooth.is_connected() else 'Disconnected'}",
        ]

        if self.joystick.is_connected():
            status_lines.append(f"Throttle: {self.joystick.get_throttle():.2f}")
            status_lines.append(f"Steering: {self.joystick.get_steering():.2f}")

        self.hud_text.text = "\n".join(status_lines)

    def _print_controls(self):
        """Print control instructions."""
        print("\n" + "=" * 50)
        print("CONTROLS:")
        print("=" * 50)
        print("Keyboard:")
        print("  W/↑     - Forward")
        print("  S/↓     - Backward")
        print("  A/←     - Turn Left")
        print("  D/→     - Turn Right")
        print("  Space   - Brake")
        print("  H       - Toggle HUD")
        print("  Q       - Quit")
        print("\nJoystick (if connected):")
        print("  Left Stick - Control car")
        print("  Button B   - Brake")
        print("\nBluetooth Commands:")
        print("  'forward'  - Move forward")
        print("  'backward' - Move backward")
        print("  'left'     - Turn left")
        print("  'right'    - Turn right")
        print("  'stop'     - Stop the car")
        print("=" * 50)

    def _bluetooth_callback(self, message):
        """
        Handle incoming Bluetooth messages.

        Args:
            message: Command string from Bluetooth device
        """
        print(f"[Bluetooth] Received: {message}")

        # Parse the command
        command = CommandParser.parse_command(message)

        # Execute the command
        if command['action'] == 'forward':
            self.car.move_forward()
        elif command['action'] == 'backward':
            self.car.move_backward()
        elif command['action'] == 'left':
            self.car.turn_left()
        elif command['action'] == 'right':
            self.car.turn_right()
        elif command['action'] == 'stop':
            self.car.speed = 0
        elif command['action'] == 'brake':
            self.car.brake()

    def _handle_keyboard(self):
        """Handle keyboard input for car control."""
        keys = keysdown()

        # Quit
        if 'q' in keys:
            self.running = False
            return

        # Toggle HUD
        if 'h' in keys:
            self.show_hud = not self.show_hud
            time.sleep(0.2)  # Debounce

        if not self.keyboard_controls_enabled:
            return

        # Movement controls
        if 'w' in keys or 'up' in keys:
            self.car.move_forward()
        if 's' in keys or 'down' in keys:
            self.car.move_backward()
        if 'a' in keys or 'left' in keys:
            self.car.turn_left()
        if 'd' in keys or 'right' in keys:
            self.car.turn_right()
        if ' ' in keys:  # Spacebar for brake
            self.car.brake()

    def _handle_joystick(self):
        """Handle joystick input for car control."""
        if not self.joystick.is_connected():
            return

        # Update joystick state
        self.joystick.update()

        # Get throttle and steering values
        throttle = self.joystick.get_throttle()
        steering = self.joystick.get_steering()

        # Apply throttle
        if throttle > 0.1:
            self.car.move_forward(dt=0.01 * throttle)
        elif throttle < -0.1:
            self.car.move_backward(dt=0.01 * abs(throttle))

        # Apply steering
        if steering > 0.1:
            self.car.turn_right(dt=0.01 * abs(steering))
        elif steering < -0.1:
            self.car.turn_left(dt=0.01 * abs(steering))

        # Check brake button
        if self.joystick.get_brake_value() > 0.5:
            self.car.brake()

    def _update_camera(self):
        """Update camera to follow the car."""
        car_pos = self.car.get_position()

        # Camera follows car from behind and above
        offset = rotate(vector(0, 5, -10), angle=self.car.angle, axis=vector(0, 1, 0))
        scene.camera.pos = car_pos + offset
        scene.camera.axis = self.car.direction

    def setup_bluetooth(self):
        """Setup Bluetooth connection (optional, called from main menu)."""
        print("\n" + "=" * 50)
        print("BLUETOOTH SETUP")
        print("=" * 50)

        choice = input("Do you want to setup Bluetooth? (y/n): ").lower()

        if choice != 'y':
            print("Skipping Bluetooth setup")
            return

        # Scan for devices
        devices = self.bluetooth.scan_sync(timeout=5.0)

        if not devices:
            print("No devices found")
            return

        # Let user choose a device
        try:
            device_num = int(input("\nEnter device number to connect: "))
            if 1 <= device_num <= len(devices):
                selected_device = devices[device_num - 1]
                success = self.bluetooth.connect_sync(selected_device.address)

                if success:
                    print(f"Successfully connected to {selected_device.name}")
                else:
                    print("Connection failed")
            else:
                print("Invalid device number")
        except ValueError:
            print("Invalid input")

    def run(self):
        """Main loop - runs the simulation."""
        print("\nStarting main loop...")
        print("Press 'Q' to quit\n")

        last_time = time.time()

        try:
            while self.running:
                rate(60)  # 60 FPS

                # Calculate delta time
                current_time = time.time()
                dt = current_time - last_time
                last_time = current_time

                # Handle inputs (priority: Joystick > Bluetooth > Keyboard)
                if self.joystick.is_connected():
                    self._handle_joystick()
                    self.keyboard_controls_enabled = False
                else:
                    self.keyboard_controls_enabled = True
                    self._handle_keyboard()

                # Update car physics and rendering
                self.car.update(dt=dt * 100)  # Scale dt for better control

                # Update camera to follow car
                self._update_camera()

                # Update HUD
                self._update_hud()

        except KeyboardInterrupt:
            print("\nInterrupted by user")
        finally:
            self.cleanup()

    def cleanup(self):
        """Cleanup resources before exit."""
        print("\nCleaning up...")

        if self.bluetooth.is_connected():
            self.bluetooth.disconnect_sync()

        if self.joystick.is_connected():
            self.joystick.disconnect()

        print("Goodbye!")


def main():
    """Main entry point."""
    # Create the car control system
    system = CarControlSystem()

    # Optional: Setup Bluetooth
    system.setup_bluetooth()

    # Run the main loop
    system.run()


if __name__ == "__main__":
    main()