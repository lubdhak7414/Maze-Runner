Here is a simple, human-readable `README.md` for your project.

***

# 3D Maze Runner (OpenGL) 🎮

Hi! This is a 3D Maze Runner game I built using Python and OpenGL. It's a retro-style shooter/explorer where two players take turns trying to survive a randomly generated maze, collect treasure, and find the exit.

## 🐍 How to Run

1.  **Install Python** (if you haven't already).
2.  **Install the OpenGL library**:
    You'll need `PyOpenGL` to run this. Open your terminal or command prompt and run:
    ```bash
    pip install PyOpenGL PyOpenGL_accelerate
    ```
3.  **Run the game**:
    ```bash
    python main.py
    ```

## 🕹️ Controls

The game is played in two phases. Player 1 goes first, then Player 2.

| Action | Player 1 | Player 2 |
| :--- | :---: | :---: |
| **Move** | `W` `A` `S` `D` | `Arrow Keys` |
| **Shoot** | Left Mouse Click | Left Mouse Click |
| **Start P2 Turn** | — | `Spacebar` (at intermission) |
| **Restart Game** | `R` | `R` |

## 🌟 Features & Gameplay

*   **Random Mazes:** Every time you play, the map is different.
*   **Minimap:** There's a 2D map in the corner so you don't get totally lost.
*   **Enemies:**
    *   🔴 **Normal:** Just wanders around.
    *   🟠 **Fast:** Moves quick, hard to hit.
    *   🟡 **Tank:** Slow but takes a lot of bullets to kill.
*   **Items:**
    *   💎 **Treasure:** Grabbing these increases your score.
    *   🛡️ **Powerups:** Look for floating cubes! They give Speed, Shields, or Ammo.
    *   🌀 **Portals:** Step into a glowing sphere to teleport across the map.
    *   🕸️ **Spiderwebs:** Watch your step; these slow you down.
    *   💣 **Traps:** Avoid the spikes on the floor!

## 🏆 How to Win

1.  **Survive:** You have 3 lives. Don't let the enemies touch you.
2.  **Score:** Collect treasures and kill enemies to get points.
3.  **Escape:** Find the green exit zone before the 120-second timer runs out.
4.  **Beat your friend:** After Player 1 finishes (or dies), Player 2 gets a turn. The player with the highest score wins!

## 📝 Notes

*   The game uses basic geometric shapes (cubes, spheres) to keep things simple and retro.
*   If the game crashes on startup, make sure your graphics drivers are updated and you have `freeglut` installed (usually comes with PyOpenGL on Windows, but Linux users might need `sudo apt-get install freeglut3-dev`).

---
*Enjoy the maze!* 🏃💨
