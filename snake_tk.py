import tkinter as tk
import random

WIDTH = 600
HEIGHT = 400
SCALE = 20  
DELAY = 100  

class SnakeGame:
    def __init__(self, root):
        self.root = root
        self.canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT, bg="black")
        self.canvas.pack()
        self.reset()
        root.bind("<Key>", self.on_key)
        self.running = True
        self.loop()

    def reset(self):
        self.direction = (1, 0)  
        mid_x = (WIDTH // SCALE) // 2
        mid_y = (HEIGHT // SCALE) // 2
        self.snake = [(mid_x, mid_y), (mid_x-1, mid_y), (mid_x-2, mid_y)]
        self.place_food()
        self.score = 0
        self.draw()

    def place_food(self):
        max_x = WIDTH // SCALE
        max_y = HEIGHT // SCALE
        while True:
            self.food = (random.randrange(max_x), random.randrange(max_y))
            if self.food not in self.snake:
                break

    def on_key(self, event):
        key = event.keysym
        dx, dy = self.direction
        if key in ("Left", "a") and dx == 0:
            self.direction = (-1, 0)
        elif key in ("Right", "d") and dx == 0:
            self.direction = (1, 0)
        elif key in ("Up", "w") and dy == 0:
            self.direction = (0, -1)
        elif key in ("Down", "s") and dy == 0:
            self.direction = (0, 1)
        elif key == "r":
            self.reset()

    def loop(self):
        if self.running:
            self.step()
            self.draw()
        self.root.after(DELAY, self.loop)

    def step(self):
        head = self.snake[0]
        new_head = (head[0] + self.direction[0], head[1] + self.direction[1])

        max_x = WIDTH // SCALE
        max_y = HEIGHT // SCALE

       
        if (new_head[0] < 0 or new_head[0] >= max_x
            or new_head[1] < 0 or new_head[1] >= max_y
            or new_head in self.snake):
            self.running = False
            self.canvas.create_text(WIDTH//2, HEIGHT//2, text=f"Game Over\nScore: {self.score}\nPress R to restart",
                                    fill="white", font=("Helvetica", 20), justify=tk.CENTER)
            return

        self.snake.insert(0, new_head)

        if new_head == self.food:
            self.score += 1
            self.place_food()
        else:
            self.snake.pop() 

    def draw(self):
        self.canvas.delete("all")
        
        fx, fy = self.food
        self.draw_cell(fx, fy, "red")
        
        for i, (x, y) in enumerate(self.snake):
            color = "lime" if i == 0 else "#00a000"
            self.draw_cell(x, y, color)
       
        self.canvas.create_text(60, 12, text=f"Score: {self.score}", fill="white", anchor="nw", font=("Helvetica", 12))

    def draw_cell(self, gx, gy, color):
        x1 = gx * SCALE
        y1 = gy * SCALE
        x2 = x1 + SCALE
        y2 = y1 + SCALE
        self.canvas.create_rectangle(x1, y1, x2, y2, fill=color, outline="black")

if __name__ == "__main__":
    root = tk.Tk()
    root.title("Uss (Snake) - Tkinter")
    game = SnakeGame(root)
    root.mainloop()
