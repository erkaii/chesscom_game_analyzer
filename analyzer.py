import requests
import chess
import chess.pgn
from datetime import datetime
from collections import defaultdict
import tkinter as tk
from tkinter import ttk, messagebox
from io import StringIO
import threading
import os
import json
import time
from bs4 import BeautifulSoup
import re

class ChessAnalyzer:
    def __init__(self, root):
        self.root = root
        self.root.title("Chess.com Position Analyzer")
        self.root.geometry("950x650")
        
        self.games = []
        self.analysis = {}
        self.cache_dir = "chess_cache"
        
        # Create cache directory if it doesn't exist
        if not os.path.exists(self.cache_dir):
            os.makedirs(self.cache_dir)
        
        self.setup_ui()
        
    def setup_ui(self):
        # Main container
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # Username section
        ttk.Label(main_frame, text="Chess.com Username:", font=('Arial', 12, 'bold')).grid(
            row=0, column=0, sticky=tk.W, pady=5
        )
        self.username_var = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.username_var, width=30, font=('Arial', 11)).grid(
            row=0, column=1, sticky=(tk.W, tk.E), padx=5, pady=5
        )
        
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=0, column=2, padx=5, pady=5)
        
        ttk.Button(button_frame, text="Fetch Games", command=self.fetch_games_thread).pack(side=tk.LEFT, padx=2)
        
        # Status label
        self.status_var = tk.StringVar(value="Enter username and click Fetch Games")
        ttk.Label(main_frame, textvariable=self.status_var, foreground="blue", font=('Arial', 10)).grid(
            row=1, column=0, columnspan=3, sticky=tk.W, pady=5
        )
        
        # Progress bar
        self.progress = ttk.Progressbar(main_frame, mode='indeterminate')
        self.progress.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)
        
        # Filters frame
        filter_frame = ttk.LabelFrame(main_frame, text="Filters", padding="10")
        filter_frame.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=10)
        filter_frame.columnconfigure(1, weight=1)
        filter_frame.columnconfigure(3, weight=1)
        
        # Time Control
        ttk.Label(filter_frame, text="Time Control:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        self.time_control_var = tk.StringVar(value="all")
        time_controls = ["all", "bullet", "blitz", "rapid", "daily"]
        ttk.Combobox(filter_frame, textvariable=self.time_control_var, values=time_controls, 
                     state="readonly", width=15).grid(row=0, column=1, sticky=tk.W, padx=5, pady=5)
        
        # Result
        ttk.Label(filter_frame, text="Result:").grid(row=0, column=2, sticky=tk.W, padx=5, pady=5)
        self.result_var = tk.StringVar(value="all")
        results = ["all", "win", "loss", "draw"]
        ttk.Combobox(filter_frame, textvariable=self.result_var, values=results, 
                     state="readonly", width=15).grid(row=0, column=3, sticky=tk.W, padx=5, pady=5)
        
        # Side
        ttk.Label(filter_frame, text="Side:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=5)
        self.side_var = tk.StringVar(value="all")
        sides = ["all", "white", "black"]
        ttk.Combobox(filter_frame, textvariable=self.side_var, values=sides, 
                     state="readonly", width=15).grid(row=1, column=1, sticky=tk.W, padx=5, pady=5)
        
        # Date From
        ttk.Label(filter_frame, text="Date From (YYYY-MM-DD):").grid(row=1, column=2, sticky=tk.W, padx=5, pady=5)
        self.date_from_var = tk.StringVar()
        ttk.Entry(filter_frame, textvariable=self.date_from_var, width=15).grid(
            row=1, column=3, sticky=tk.W, padx=5, pady=5
        )
        
        # Date To
        ttk.Label(filter_frame, text="Date To (YYYY-MM-DD):").grid(row=2, column=0, sticky=tk.W, padx=5, pady=5)
        self.date_to_var = tk.StringVar()
        ttk.Entry(filter_frame, textvariable=self.date_to_var, width=15).grid(
            row=2, column=1, sticky=tk.W, padx=5, pady=5
        )
        
        # Analyze button
        ttk.Button(filter_frame, text="Analyze Positions", command=self.analyze_positions).grid(
            row=2, column=2, columnspan=2, pady=10
        )
        
        # Results frame
        results_frame = ttk.Frame(main_frame)
        results_frame.grid(row=4, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=10)
        results_frame.columnconfigure(0, weight=1)
        results_frame.rowconfigure(1, weight=1)
        main_frame.rowconfigure(4, weight=1)
        
        # Move selector
        move_frame = ttk.Frame(results_frame)
        move_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=5)
        move_frame.columnconfigure(2, weight=1)
        
        ttk.Label(move_frame, text="Move Number:", font=('Arial', 11, 'bold')).grid(
            row=0, column=0, padx=5
        )
        
        self.move_var = tk.IntVar(value=0)
        self.max_move = 0
        
        # Navigation buttons
        ttk.Button(move_frame, text="◄ Previous", command=self.previous_move).grid(
            row=0, column=1, padx=5
        )
        
        self.move_label = ttk.Label(move_frame, text="Move 0 (Starting Position)", 
                                     font=('Arial', 11))
        self.move_label.grid(row=0, column=2, padx=10)
        
        ttk.Button(move_frame, text="Next ►", command=self.next_move).grid(
            row=0, column=3, padx=5
        )
        
        # Board and info frame
        board_info_frame = ttk.Frame(results_frame)
        board_info_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        board_info_frame.columnconfigure(0, weight=1)
        board_info_frame.columnconfigure(1, weight=0)
        
        # Chess board canvas
        self.board_canvas = tk.Canvas(board_info_frame, width=300, height=300, bg="white")
        self.board_canvas.grid(row=0, column=0, padx=10, pady=10)
        
        # Info panel
        info_panel = ttk.Frame(board_info_frame)
        info_panel.grid(row=0, column=1, sticky=(tk.N, tk.S, tk.E), padx=10, pady=10)
        
        ttk.Label(info_panel, text="Position Statistics", font=('Arial', 12, 'bold')).pack(pady=5)
        
        self.occurrence_label = ttk.Label(info_panel, text="Occurrences: -", font=('Arial', 11))
        self.occurrence_label.pack(pady=5)
        
        self.percentage_label = ttk.Label(info_panel, text="Percentage: -", font=('Arial', 11))
        self.percentage_label.pack(pady=5)
        
        self.total_games_label = ttk.Label(info_panel, text="Total Filtered Games: -", font=('Arial', 11))
        self.total_games_label.pack(pady=5)
    
    def get_cache_path(self, username):
        """Get cache file path for username"""
        return os.path.join(self.cache_dir, f"{username.lower()}_games.json")
    
    def load_from_cache(self):
        """Load games from cache file"""
        username = self.username_var.get().strip()
        if not username:
            messagebox.showerror("Error", "Please enter a username")
            return
        
        cache_path = self.get_cache_path(username)
        if not os.path.exists(cache_path):
            messagebox.showwarning("No Cache", f"No cached games found for {username}")
            return
        
        try:
            with open(cache_path, 'r', encoding='utf-8') as f:
                self.games = json.load(f)
            self.status_var.set(f"Loaded {len(self.games)} games from cache")
            messagebox.showinfo("Success", f"Loaded {len(self.games)} games from cache")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load cache: {str(e)}")
    
    def save_to_cache(self, username):
        """Save games to cache file"""
        cache_path = self.get_cache_path(username)
        try:
            with open(cache_path, 'w', encoding='utf-8') as f:
                json.dump(self.games, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Failed to save cache: {str(e)}")
    
    def fetch_games_thread(self):
        # Check cache first
        username = self.username_var.get().strip()
        if not username:
            messagebox.showerror("Error", "Please enter a username")
            return
        
        cache_path = self.get_cache_path(username)
        if os.path.exists(cache_path):
            # Ask user if they want to use cached games or re-fetch
            result = messagebox.askyesnocancel(
                "Cache Found", 
                f"Found cached games for {username}.\n\n"
                "Yes: Load from cache\n"
                "No: Re-fetch from Chess.com\n"
                "Cancel: Cancel operation"
            )
            
            if result is None:  # Cancel
                return
            elif result:  # Yes - use cache
                self.load_from_cache()
                return
            # else: No - continue to fetch
        
        thread = threading.Thread(target=self.fetch_games, daemon=True)
        thread.start()
        
    def fetch_games(self):
        username = self.username_var.get().strip()
        if not username:
            messagebox.showerror("Error", "Please enter a username")
            return
        
        self.progress.start()
        self.status_var.set("Fetching games from Chess.com...")
        self.games = []
        
        try:
            # First try to get game archives using the public API
            archives_url = f"https://api.chess.com/pub/player/{username}/games/archives"
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
            
            response = requests.get(archives_url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                archives = response.json().get('archives', [])
                
                # Fetch games from each archive
                recent_archives = archives[-12:]  # Last 12 months
                total_games = 0
                
                for i, archive_url in enumerate(recent_archives):
                    self.status_var.set(f"Downloading games... ({i+1}/{len(recent_archives)}) - {total_games} games so far")
                    
                    try:
                        games_response = requests.get(archive_url, headers=headers, timeout=10)
                        if games_response.status_code == 200:
                            games_data = games_response.json().get('games', [])
                            
                            # Extract relevant game data
                            for game in games_data:
                                game_info = {
                                    'pgn': game.get('pgn', ''),
                                    'white': game.get('white', {}).get('username', ''),
                                    'black': game.get('black', {}).get('username', ''),
                                    'white_result': game.get('white', {}).get('result', ''),
                                    'black_result': game.get('black', {}).get('result', ''),
                                    'time_control': game.get('time_control', ''),
                                    'end_time': game.get('end_time', 0),
                                    'url': game.get('url', '')
                                }
                                self.games.append(game_info)
                                total_games += 1
                        
                        time.sleep(0.5)  # Be nice to the API
                    except Exception as e:
                        print(f"Error fetching archive {archive_url}: {e}")
                        continue
                
                if total_games > 0:
                    self.save_to_cache(username)
                    self.status_var.set(f"Successfully loaded {total_games} games and saved to cache!")
                    messagebox.showinfo("Success", f"Fetched {total_games} games!\nSaved to cache for future use.")
                else:
                    self.status_var.set("No games found")
                    messagebox.showwarning("No Games", "No games found for this user")
            else:
                # Fallback: Try scraping game list from profile
                self.status_var.set("API method failed, trying alternative method...")
                self.scrape_games_from_profile(username, headers)
                
        except Exception as e:
            self.status_var.set("Error fetching games")
            messagebox.showerror("Error", f"Failed to fetch games: {str(e)}")
        finally:
            self.progress.stop()
    
    def scrape_games_from_profile(self, username, headers):
        """Alternative method: scrape games from user profile"""
        try:
            profile_url = f"https://www.chess.com/games/archive/{username}"
            response = requests.get(profile_url, headers=headers, timeout=10)
            
            if response.status_code != 200:
                raise Exception("Could not access user profile")
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Find game links - this is a simplified approach
            # In practice, you'd need to parse the page structure more carefully
            game_links = []
            for link in soup.find_all('a', href=True):
                if '/game/live/' in link['href'] or '/game/daily/' in link['href']:
                    game_links.append(link['href'])
            
            # Limit to reasonable number
            game_links = list(set(game_links))[:100]
            
            for i, game_url in enumerate(game_links):
                self.status_var.set(f"Downloading game {i+1}/{len(game_links)}")
                
                if not game_url.startswith('http'):
                    game_url = f"https://www.chess.com{game_url}"
                
                try:
                    # Download PGN
                    pgn_url = game_url.replace('/game/', '/game/pgn/')
                    pgn_response = requests.get(pgn_url, headers=headers, timeout=10)
                    
                    if pgn_response.status_code == 200:
                        game_info = {
                            'pgn': pgn_response.text,
                            'white': '',
                            'black': '',
                            'white_result': '',
                            'black_result': '',
                            'time_control': '',
                            'end_time': 0,
                            'url': game_url
                        }
                        
                        # Parse PGN to extract metadata
                        self.parse_pgn_metadata(game_info)
                        self.games.append(game_info)
                    
                    time.sleep(1)  # Be respectful with scraping
                except Exception as e:
                    print(f"Error downloading game {game_url}: {e}")
                    continue
            
            if self.games:
                self.save_to_cache(username)
                self.status_var.set(f"Fetched {len(self.games)} games via scraping and saved to cache!")
                messagebox.showinfo("Success", f"Fetched {len(self.games)} games!\nSaved to cache for future use.")
            else:
                raise Exception("Could not fetch any games")
                
        except Exception as e:
            raise Exception(f"Scraping failed: {str(e)}")
    
    def parse_pgn_metadata(self, game_info):
        """Extract metadata from PGN text"""
        pgn = game_info['pgn']
        
        # Extract white player
        white_match = re.search(r'\[White\s+"([^"]+)"\]', pgn)
        if white_match:
            game_info['white'] = white_match.group(1)
        
        # Extract black player
        black_match = re.search(r'\[Black\s+"([^"]+)"\]', pgn)
        if black_match:
            game_info['black'] = black_match.group(1)
        
        # Extract result
        result_match = re.search(r'\[Result\s+"([^"]+)"\]', pgn)
        if result_match:
            result = result_match.group(1)
            if result == "1-0":
                game_info['white_result'] = "win"
                game_info['black_result'] = "checkmated"
            elif result == "0-1":
                game_info['white_result'] = "checkmated"
                game_info['black_result'] = "win"
            elif result == "1/2-1/2":
                game_info['white_result'] = "agreed"
                game_info['black_result'] = "agreed"
        
        # Extract time control
        tc_match = re.search(r'\[TimeControl\s+"([^"]+)"\]', pgn)
        if tc_match:
            game_info['time_control'] = tc_match.group(1)
        
        # Extract date
        date_match = re.search(r'\[Date\s+"([^"]+)"\]', pgn)
        if date_match:
            date_str = date_match.group(1)
            try:
                dt = datetime.strptime(date_str, "%Y.%m.%d")
                game_info['end_time'] = int(dt.timestamp())
            except:
                pass
    
    def get_time_class(self, time_control):
        """Determine time class from time control string"""
        if not time_control:
            return "unknown"
        
        if '/' in time_control:
            return "daily"
        
        try:
            if '+' in time_control:
                base_time = int(time_control.split('+')[0])
            else:
                base_time = int(time_control)
            
            if base_time < 180:
                return "bullet"
            elif base_time < 600:
                return "blitz"
            else:
                return "rapid"
        except:
            return "unknown"
    
    def filter_games(self):
        """Apply filters to games"""
        username = self.username_var.get().strip().lower()
        filtered = []
        
        for game in self.games:
            # Check side
            is_white = game['white'].lower() == username
            if self.side_var.get() == "white" and not is_white:
                continue
            if self.side_var.get() == "black" and is_white:
                continue
            
            # Check time control
            time_class = self.get_time_class(game.get('time_control'))
            if self.time_control_var.get() != "all" and time_class != self.time_control_var.get():
                continue
            
            # Check result
            player_result = game['white_result'] if is_white else game['black_result']
            
            if self.result_var.get() == "win" and player_result != "win":
                continue
            if self.result_var.get() == "loss" and player_result not in ["checkmated", "timeout", "resigned", "abandoned"]:
                continue
            if self.result_var.get() == "draw" and player_result not in ["agreed", "repetition", "stalemate", "insufficient", "timevsinsufficient", "50move"]:
                continue
            
            # Check date
            if game['end_time'] > 0:
                game_date = datetime.fromtimestamp(game['end_time'])
                if self.date_from_var.get():
                    try:
                        date_from = datetime.strptime(self.date_from_var.get(), "%Y-%m-%d")
                        if game_date < date_from:
                            continue
                    except ValueError:
                        pass
                
                if self.date_to_var.get():
                    try:
                        date_to = datetime.strptime(self.date_to_var.get(), "%Y-%m-%d")
                        if game_date > date_to:
                            continue
                    except ValueError:
                        pass
            
            filtered.append(game)
        
        return filtered
    
    def analyze_positions(self):
        """Analyze positions across filtered games"""
        filtered_games = self.filter_games()
        
        if not filtered_games:
            messagebox.showwarning("No Games", "No games match the current filters")
            return
        
        self.status_var.set("Analyzing positions...")
        positions_by_move = defaultdict(lambda: defaultdict(int))
        
        for game in filtered_games:
            try:
                pgn = StringIO(game['pgn'])
                parsed_game = chess.pgn.read_game(pgn)
                
                if not parsed_game:
                    continue
                
                board = parsed_game.board()
                move_number = 0
                
                # Count starting position
                positions_by_move[move_number][board.fen()] += 1
                
                # Iterate through moves
                for move in parsed_game.mainline_moves():
                    board.push(move)
                    move_number += 1
                    positions_by_move[move_number][board.fen()] += 1
                
            except Exception as e:
                continue
        
        # Find most common position for each move
        self.analysis = {}
        for move_num, positions in positions_by_move.items():
            most_common = max(positions.items(), key=lambda x: x[1])
            total = sum(positions.values())
            self.analysis[move_num] = {
                'fen': most_common[0],
                'count': most_common[1],
                'total': total
            }
        
        if self.analysis:
            max_move = max(self.analysis.keys())
            self.max_move = max_move
            self.move_var.set(0)
            self.update_board()
            self.status_var.set(f"Analysis complete! Analyzed {len(filtered_games)} games.")
        else:
            messagebox.showwarning("No Data", "Could not analyze any games")
            self.status_var.set("Analysis failed")
    
    def previous_move(self):
        """Go to previous move"""
        current = self.move_var.get()
        if current > 0:
            self.move_var.set(current - 1)
            self.update_board()
    
    def next_move(self):
        """Go to next move"""
        current = self.move_var.get()
        if current < self.max_move:
            self.move_var.set(current + 1)
            self.update_board()
    
    def update_board(self, *args):
        """Update board display based on selected move"""
        move_num = int(self.move_var.get())
        
        if move_num == 0:
            self.move_label.config(text="Move 0 (Starting Position)")
        else:
            self.move_label.config(text=f"Move {move_num}")
        
        if move_num in self.analysis:
            data = self.analysis[move_num]
            self.draw_board(data['fen'])
            self.occurrence_label.config(text=f"Occurrences: {data['count']}")
            percentage = (data['count'] / data['total']) * 100
            self.percentage_label.config(text=f"Percentage: {percentage:.1f}%")
            self.total_games_label.config(text=f"Total Filtered Games: {data['total']}")
    
    def draw_board(self, fen):
        """Draw chess board from FEN"""
        self.board_canvas.delete("all")
        square_size = 36
        
        # Unicode pieces
        pieces = {
            'P': '♙', 'N': '♘', 'B': '♗', 'R': '♖', 'Q': '♕', 'K': '♔',
            'p': '♟', 'n': '♞', 'b': '♝', 'r': '♜', 'q': '♛', 'k': '♚'
        }
        
        board = chess.Board(fen)
        
        # Draw squares
        for row in range(8):
            for col in range(8):
                x1 = col * square_size
                y1 = row * square_size
                x2 = x1 + square_size
                y2 = y1 + square_size
                
                color = "#F0D9B5" if (row + col) % 2 == 0 else "#B58863"
                self.board_canvas.create_rectangle(x1, y1, x2, y2, fill=color, outline="")
                
                # Draw piece
                square = chess.square(col, 7 - row)
                piece = board.piece_at(square)
                if piece:
                    piece_symbol = pieces[piece.symbol()]
                    self.board_canvas.create_text(
                        x1 + square_size // 2, y1 + square_size // 2,
                        text=piece_symbol, font=('Arial', 24), fill="black"
                    )

if __name__ == "__main__":
    root = tk.Tk()
    app = ChessAnalyzer(root)
    root.mainloop()
