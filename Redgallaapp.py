import streamlit as st
import tkinter as tk
from tkinter import messagebox
import random

st.title("Redgallasystem")

HOUSE_FEE = 0.10
INTEREST_RATE = 0.10  # 10% interest per round

# --- State ---
players = {}
player_names = []

bets_locked = False
rig_mode = "Random"
big_mode = False

def init_bets():
    return [
        {"name": "Bet 1", "choices": {"yes": [], "no": []}, "rig": "Random"},
        {"name": "Bet 2", "choices": {"yes": [], "no": []}, "rig": "Random"},
        {"name": "Bet 3", "choices": {"yes": [], "no": []}, "rig": "Random"},
    ]

bets = init_bets()

# --- Utilities ---
def play_sound():
    try:
        root.bell()
    except:
        pass

# --- Player Management ---
def add_player():
    name = new_name_entry.get().strip()
    if not name:
        return

    if name in players:
        messagebox.showwarning("Exists", "Player already exists")
        return

    try:
        balance = int(balance_entry.get())
    except:
        balance = 1000

    players[name] = {"balance": balance, "debt": 0}
    player_names.append(name)

    update_player_dropdown()
    selected_player.set(name)

    new_name_entry.delete(0, tk.END)
    update_status()
    update_leaderboard()

def update_player_dropdown():
    menu = player_dropdown["menu"]
    menu.delete(0, "end")

    for p in player_names:
        menu.add_command(label=p, command=lambda value=p: selected_player.set(value))

# --- Finance ---
def edit_balance():
    name = selected_player.get()
    if not name:
        return

    try:
        players[name]["balance"] = int(edit_balance_entry.get())
        messagebox.showinfo("Updated", f"{name} balance updated")
    except:
        messagebox.showerror("Error", "Invalid number")
    
    update_status()
    update_leaderboard()

def edit_debt():
    name = selected_player.get()
    if not name:
        return

    try:
        players[name]["debt"] = int(edit_debt_entry.get())
        messagebox.showinfo("Updated", f"{name} debt updated")
    except:
        messagebox.showerror("Error", "Invalid number")

    update_status()
    update_leaderboard()

def give_loan():
    name = selected_player.get()
    if not name:
        return

    try:
        amount = int(loan_entry.get())
        if amount <= 0:
            raise ValueError
    except:
        messagebox.showerror("Error", "Invalid loan")
        return

    players[name]["balance"] += amount
    players[name]["debt"] += amount

    messagebox.showinfo("Loan", f"{name} received {amount}")
    update_status()
    update_leaderboard()

def apply_interest():
    for name in players:
        debt = players[name]["debt"]
        if debt > 0:
            interest = int(debt * INTEREST_RATE)
            players[name]["debt"] += interest

# --- Rigging ---
def get_outcome(bet):
    mode = bet["rig"]

    if mode == "ForceYes":
        return "yes"
    if mode == "ForceNo":
        return "no"

    yes_total = sum(p["amount"] for p in bet["choices"]["yes"])
    no_total = sum(p["amount"] for p in bet["choices"]["no"])

    if mode == "House":
        return "yes" if yes_total > no_total else "no"

    return random.choice(["yes", "no"])

# --- Betting ---
def place_bet(bet_index, choice, entry):
    if bets_locked:
        return

    name = selected_player.get()
    if not name:
        return

    try:
        amount = int(entry.get())
        if amount <= 0:
            raise ValueError
    except:
        return

    if players[name]["balance"] < amount:
        messagebox.showerror("No funds", "Not enough balance")
        return

    players[name]["balance"] -= amount

    bets[bet_index]["choices"][choice].append({
        "player": name,
        "amount": amount
    })

    entry.delete(0, tk.END)
    update_odds()

# --- Odds ---
def update_odds():
    odds_text.delete("1.0", tk.END)

    for bet in bets:
        yes_total = sum(p["amount"] for p in bet["choices"]["yes"])
        no_total = sum(p["amount"] for p in bet["choices"]["no"])
        total = yes_total + no_total

        odds_text.insert(tk.END, f"{bet['name']}\n")

        if total == 0:
            odds_text.insert(tk.END, " No bets yet\n\n")
            continue

        odds_text.insert(tk.END, f" YES: {total/yes_total:.2f}x\n" if yes_total else "")
        odds_text.insert(tk.END, f" NO : {total/no_total:.2f}x\n\n" if no_total else "")

# --- Game Flow ---
def lock_bets():
    global bets_locked
    bets_locked = True
    play_sound()

def resolve_bets():
    if not bets_locked:
        return

    output.delete("1.0", tk.END)

    for bet in bets:
        output.insert(tk.END, f"\n=== {bet['name']} ===\n")

        winning_choice = get_outcome(bet)
        output.insert(tk.END, f"Result: {winning_choice.upper()}\n")

        winners = bet["choices"][winning_choice]
        losers = bet["choices"]["no" if winning_choice == "yes" else "yes"]

        total_pool = sum(p["amount"] for p in winners + losers)
        house_cut = total_pool * HOUSE_FEE
        payout_pool = total_pool - house_cut
        winning_pool = sum(p["amount"] for p in winners)

        if winning_pool == 0:
            output.insert(tk.END, "No winners\n")
            continue

        multiplier = payout_pool / winning_pool

        for p in winners:
            payout = p["amount"] * multiplier
            player = players[p["player"]]

            # repay debt first = Change this if you want manuel debt replay
            if player["debt"] > 0:
                repay = min(payout, player["debt"])
                player["debt"] -= repay
                payout -= repay

            player["balance"] += payout

            output.insert(tk.END, f"{p['player']} wins {int(payout)}\n")

    update_status()
    update_leaderboard()

def reset_round():
    global bets, bets_locked
    apply_interest()  # apply interest each new round
    bets = init_bets()
    bets_locked = False
    output.delete("1.0", tk.END)
    update_odds()
    
    update_status()
    update_leaderboard()
    lambda: set_bet_rig()
    update_rig_display()

# Fixing the look 

# --- Display ---
def show_balances():
    output.insert(tk.END, "\n--- Balances ---\n")
    for name, data in players.items():
        output.insert(tk.END, f"{name}: {data['balance']} (Debt: {data['debt']})\n")

def update_leaderboard():
    leaderboard_text.delete("1.0", tk.END)

    leaderboard = sorted(players.items(), key=lambda x: x[1]["balance"], reverse=True)
    leaderboard_text.insert(tk.END, "\n   LEADERBOARD  \n\n", "title")

    for i, (name, data) in enumerate(leaderboard, 1):

        if i == 1:
            tag = "gold"
            prefix = ""
        elif i == 2:
            tag = "silver"
            prefix = ""
        elif i == 3:
            tag = "bronze"
            prefix = ""
        else:
            tag = "center"
            prefix = ""

        text = f"{prefix}{i}. {name}\n$ {data['balance']}\n\n" #Change $ for intended currency

        leaderboard_text.insert(tk.END, text, (tag, "center"))

# --- Player status ---
def update_status():
    status_text.delete("1.0", tk.END)

    status_text.insert(tk.END, "\n >> PLAYER STATUS << \n\n", "title")

    for name, data in players.items():

        balance = data["balance"]
        debt = data["debt"]

        # Balance color
        if balance > 1000:
            bal_tag = "rich"
        elif balance < 200:
            bal_tag = "poor"
        else:
            bal_tag = "neutral"

        # Debt color
        debt_tag = "debt" if debt > 0 else "neutral"

        status_text.insert(tk.END, f"{name}\n", "center")

        status_text.insert(
            tk.END,
            f"Balance: {balance}\n",
            (bal_tag, "center")
        )

        status_text.insert(
            tk.END,
            f"Debt: {debt}\n\n",
            (debt_tag, "center")
        )
        
# --- UI ---
root = tk.Tk()
root.title("Casino Terminal")

# --- Leaderboard Window ---
leaderboard_window = tk.Toplevel(root)
leaderboard_window.title("Leaderboard")

leaderboard_text = tk.Text(
    leaderboard_window,
    height=20, # The size of the window 
    width=40,
    bg="#111111",
    fg="white",
    font=("Consolas", 12),
)
leaderboard_text.pack()


# --- Player Status Window ---
status_window = tk.Toplevel(root)
status_window.title("Player Status")

status_text = tk.Text(
    status_window,
    height=20, # The size of the window 
    width=40,
    bg="#111111",
    fg="white",
    font=("Consolas", 12)
)
status_text.pack()

# The look of the leaderboard and status

leaderboard_text.tag_configure("title", justify="center", foreground="#FFF4B5",font= ("Consolas", 16, "bold")) #Bold isnt working, i assume Consolas doesnt support
status_text.tag_configure("title", foreground="#ff00ff", justify="center",font= ("Consolas", 16, "bold"))
#This might be the same idk
leaderboard_text.tag_configure("center", justify="center", foreground="white")
status_text.tag_configure("center", justify="center", foreground="white")

# Colors
leaderboard_text.tag_configure("gold", foreground="#FFD700")
leaderboard_text.tag_configure("silver", foreground="#C0C0C0")
leaderboard_text.tag_configure("bronze", foreground="#CD7F32")

status_text.tag_configure("rich", foreground="#00FF88")
status_text.tag_configure("poor", foreground="#FF5555")
status_text.tag_configure("neutral", foreground="#FFFFFF")
status_text.tag_configure("debt", foreground="#FF3333")

# Player UI
frame = tk.Frame(root)
frame.pack()

selected_player = tk.StringVar()
player_dropdown = tk.OptionMenu(frame, selected_player, "")
player_dropdown.pack(side="left")

new_name_entry = tk.Entry(frame)
new_name_entry.pack(side="left")

balance_entry = tk.Entry(frame, width=6)
balance_entry.insert(0, "1000")
balance_entry.pack(side="left")

tk.Button(frame, text="Add Player", command=add_player).pack(side="left")

# --- New windows ---

# Finance UI
finance = tk.Frame(root)
finance.pack()

edit_balance_entry = tk.Entry(finance, width=6)
edit_balance_entry.pack(side="left")
tk.Button(finance, text="Set Balance", command=edit_balance).pack(side="left")

edit_debt_entry = tk.Entry(finance, width=6)
edit_debt_entry.pack(side="left")
tk.Button(finance, text="Set Debt", command=edit_debt).pack(side="left")

loan_entry = tk.Entry(finance, width=6)
loan_entry.pack(side="left")
tk.Button(finance, text="Loan", command=give_loan).pack(side="left")

# Rig UI
def update_rig_display():
    text = "Rig Modes:\n"

    for bet in bets:
        text += f"{bet['name']}: {bet['rig']}\n"

    rig_label.config(text=text)

for i, bet in enumerate(bets):
    f = tk.LabelFrame(root, text=bet["name"])
    f.pack(fill="x")

    e = tk.Entry(f)
    e.pack(side="left")

    tk.Button(f, text="YES", command=lambda i=i, e=e: place_bet(i, "yes", e)).pack(side="left")
    tk.Button(f, text="NO", command=lambda i=i, e=e: place_bet(i, "no", e)).pack(side="left")

    # --- FIXED rig selector ---
    rig_var = tk.StringVar(value="Random")

    def set_bet_rig(index, var):
        bets[index]["rig"] = var.get()
        update_rig_display()

    rig_menu = tk.OptionMenu(
        f,
        rig_var,
        "Random",
        "House",
        "ForceYes",
        "ForceNo",
        command=lambda value, index=i, var=rig_var: set_bet_rig(index, var)
    )
    rig_menu.pack(side="right")
# Controls
controls = tk.Frame(root)
controls.pack()

tk.Button(controls, text="Lock", command=lock_bets).pack(side="left")
tk.Button(controls, text="Resolve", command=resolve_bets).pack(side="left")
tk.Button(controls, text="Next Round", command=reset_round).pack(side="left")

rig_label = tk.Label(root, text="Rig Modes:\n", justify="left", font=("Consolas", 10))
rig_label.pack()

# Rigging
rig = tk.Frame(root)
rig.pack()


# Output
odds_text = tk.Text(root, height=6)
odds_text.pack()

output = tk.Text(root, height=12)
output.pack()

update_odds()
update_rig_display()
root.mainloop()