import sqlite3
import json
import time
from typing import Optional, Dict, Any, List, Tuple
from datetime import datetime

class LocalActionLearner:
    def __init__(self, db_path='eva_brain.db'):
        """Local learning database - no cloud needed"""
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.setup_database()
        print("🧠 Learning system initialized")
    
    def setup_database(self):
        """Create local learning database"""
        self.conn.executescript('''
            CREATE TABLE IF NOT EXISTS actions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                command TEXT NOT NULL,
                app TEXT NOT NULL,
                action_type TEXT NOT NULL,
                coordinates TEXT,
                template_name TEXT,
                ocr_text TEXT,
                success_count INTEGER DEFAULT 0,
                failure_count INTEGER DEFAULT 0,
                success_rate REAL DEFAULT 0.0,
                avg_response_time REAL DEFAULT 0.0,
                last_used DATETIME DEFAULT CURRENT_TIMESTAMP,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );
            
            CREATE TABLE IF NOT EXISTS learning_stats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_date DATE DEFAULT CURRENT_DATE,
                commands_executed INTEGER DEFAULT 0,
                successful_commands INTEGER DEFAULT 0,
                learned_patterns INTEGER DEFAULT 0,
                avg_accuracy REAL DEFAULT 0.0
            );
            
            CREATE TABLE IF NOT EXISTS command_context (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                command TEXT,
                previous_command TEXT,
                app_state TEXT,
                window_title TEXT,
                success INTEGER,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            );
            
            CREATE TABLE IF NOT EXISTS ui_patterns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                app_name TEXT,
                element_type TEXT,
                element_text TEXT,
                coordinates TEXT,
                screenshot_hash TEXT,
                confidence REAL,
                last_verified DATETIME DEFAULT CURRENT_TIMESTAMP
            );
        ''')
        self.conn.commit()
    
    def record_action(self, command: str, app: str, action_type: str, 
                     coordinates: Optional[Tuple[int, int]] = None,
                     template_name: Optional[str] = None,
                     ocr_text: Optional[str] = None,
                     success: bool = True,
                     response_time: float = 0.0):
        """Record action outcome for learning"""
        try:
            coords_json = json.dumps(coordinates) if coordinates else None
            
            # Check if similar action exists
            cursor = self.conn.execute('''
                SELECT id, success_count, failure_count, avg_response_time 
                FROM actions 
                WHERE command=? AND app=? AND action_type=?
            ''', (command, app, action_type))
            
            existing = cursor.fetchone()
            
            if existing:
                # Update existing record
                action_id, success_count, failure_count, avg_time = existing
                
                if success:
                    success_count += 1
                else:
                    failure_count += 1
                
                total_attempts = success_count + failure_count
                success_rate = success_count / total_attempts if total_attempts > 0 else 0.0
                
                # Update average response time
                new_avg_time = ((avg_time * (total_attempts - 1)) + response_time) / total_attempts
                
                self.conn.execute('''
                    UPDATE actions 
                    SET success_count=?, failure_count=?, success_rate=?, 
                        avg_response_time=?, coordinates=?, template_name=?, 
                        ocr_text=?, last_used=CURRENT_TIMESTAMP
                    WHERE id=?
                ''', (success_count, failure_count, success_rate, new_avg_time,
                      coords_json, template_name, ocr_text, action_id))
                
            else:
                # Insert new record
                success_count = 1 if success else 0
                failure_count = 0 if success else 1
                success_rate = 1.0 if success else 0.0
                
                self.conn.execute('''
                    INSERT INTO actions 
                    (command, app, action_type, coordinates, template_name, ocr_text,
                     success_count, failure_count, success_rate, avg_response_time)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (command, app, action_type, coords_json, template_name, ocr_text,
                      success_count, failure_count, success_rate, response_time))
            
            self.conn.commit()
            
            # Update session stats
            self._update_session_stats(success)
            
            status = "Success" if success else "Failure"
            print(f"📚 Learned: {command} in {app} -> {status} (Rate: {success_rate:.1%})")
            
        except Exception as e:
            print(f"❌ Failed to record action: {e}")
    
    def get_best_action(self, command: str, app: str, action_type: str) -> Optional[Dict]:
        """Get best learned action for command"""
        try:
            cursor = self.conn.execute('''
                SELECT coordinates, template_name, ocr_text, success_rate, 
                       success_count, avg_response_time
                FROM actions 
                WHERE command=? AND app=? AND action_type=? 
                AND success_rate > 0.6 
                ORDER BY success_rate DESC, success_count DESC, avg_response_time ASC
                LIMIT 1
            ''', (command, app, action_type))
            
            result = cursor.fetchone()
            
            if result:
                coordinates, template_name, ocr_text, success_rate, success_count, avg_time = result
                coords = json.loads(coordinates) if coordinates else None
                
                print(f"🧠 Found learned pattern: {command} (Success: {success_rate:.1%}, Uses: {success_count})")
                
                return {
                    'coordinates': coords,
                    'template_name': template_name,
                    'ocr_text': ocr_text,
                    'success_rate': success_rate,
                    'success_count': success_count,
                    'avg_response_time': avg_time
                }
            
            return None
            
        except Exception as e:
            print(f"❌ Failed to get best action: {e}")
            return None
    
    def learn_ui_pattern(self, app_name: str, element_type: str, element_text: str,
                        coordinates: Tuple[int, int], screenshot_hash: str, confidence: float):
        """Learn UI element patterns for better recognition"""
        try:
            coords_json = json.dumps(coordinates)
            
            self.conn.execute('''
                INSERT OR REPLACE INTO ui_patterns 
                (app_name, element_type, element_text, coordinates, screenshot_hash, confidence)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (app_name, element_type, element_text, coords_json, screenshot_hash, confidence))
            
            self.conn.commit()
            print(f"🎨 Learned UI pattern: {element_type} '{element_text}' in {app_name}")
            
        except Exception as e:
            print(f"❌ Failed to learn UI pattern: {e}")
    
    def get_ui_pattern(self, app_name: str, element_text: str) -> Optional[Dict]:
        """Get learned UI pattern"""
        try:
            cursor = self.conn.execute('''
                SELECT coordinates, confidence, last_verified
                FROM ui_patterns
                WHERE app_name=? AND element_text LIKE ?
                ORDER BY confidence DESC, last_verified DESC
                LIMIT 1
            ''', (app_name, f"%{element_text}%"))
            
            result = cursor.fetchone()
            
            if result:
                coordinates, confidence, last_verified = result
                coords = json.loads(coordinates)
                
                return {
                    'coordinates': coords,
                    'confidence': confidence,
                    'last_verified': last_verified
                }
            
            return None
            
        except Exception as e:
            print(f"❌ Failed to get UI pattern: {e}")
            return None
    
    def record_command_context(self, command: str, previous_command: str,
                              app_state: str, window_title: str, success: bool):
        """Record command context for better prediction"""
        try:
            self.conn.execute('''
                INSERT INTO command_context 
                (command, previous_command, app_state, window_title, success)
                VALUES (?, ?, ?, ?, ?)
            ''', (command, previous_command, app_state, window_title, 1 if success else 0))
            
            self.conn.commit()
            
        except Exception as e:
            print(f"❌ Failed to record context: {e}")
    
    def _update_session_stats(self, success: bool):
        """Update daily session statistics"""
        try:
            today = datetime.now().date()
            
            # Check if today's record exists
            cursor = self.conn.execute(
                'SELECT commands_executed, successful_commands FROM learning_stats WHERE session_date = ?',
                (today,)
            )
            result = cursor.fetchone()
            
            if result:
                commands_executed, successful_commands = result
                commands_executed += 1
                if success:
                    successful_commands += 1
                
                accuracy = successful_commands / commands_executed if commands_executed > 0 else 0
                
                self.conn.execute('''
                    UPDATE learning_stats 
                    SET commands_executed=?, successful_commands=?, avg_accuracy=?
                    WHERE session_date=?
                ''', (commands_executed, successful_commands, accuracy, today))
            else:
                # Create new record
                commands_executed = 1
                successful_commands = 1 if success else 0
                accuracy = successful_commands / commands_executed
                
                self.conn.execute('''
                    INSERT INTO learning_stats 
                    (session_date, commands_executed, successful_commands, avg_accuracy)
                    VALUES (?, ?, ?, ?)
                ''', (today, commands_executed, successful_commands, accuracy))
            
            self.conn.commit()
            
        except Exception as e:
            print(f"❌ Failed to update session stats: {e}")
    
    def get_learning_stats(self) -> Dict[str, Any]:
        """Get comprehensive learning statistics"""
        try:
            stats = {}
            
            # Total learned actions
            cursor = self.conn.execute('SELECT COUNT(*) FROM actions WHERE success_rate > 0.5')
            stats['learned_actions'] = cursor.fetchone()[0]
            
            # Overall success rate
            cursor = self.conn.execute('SELECT AVG(success_rate) FROM actions')
            stats['overall_success_rate'] = cursor.fetchone()[0] or 0.0
            
            # Today's performance
            today = datetime.now().date()
            cursor = self.conn.execute('''
                SELECT commands_executed, successful_commands, avg_accuracy
                FROM learning_stats WHERE session_date = ?
            ''', (today,))
            
            result = cursor.fetchone()
            if result:
                stats['today_commands'] = result[0]
                stats['today_successful'] = result[1]
                stats['today_accuracy'] = result[2]
            else:
                stats['today_commands'] = 0
                stats['today_successful'] = 0
                stats['today_accuracy'] = 0.0
            
            # Top performing commands
            cursor = self.conn.execute('''
                SELECT command, app, success_rate, success_count
                FROM actions 
                WHERE success_rate > 0.8 
                ORDER BY success_count DESC 
                LIMIT 5
            ''')
            stats['top_commands'] = cursor.fetchall()
            
            # Commands needing improvement
            cursor = self.conn.execute('''
                SELECT command, app, success_rate, failure_count
                FROM actions 
                WHERE success_rate < 0.5 AND failure_count > 2
                ORDER BY failure_count DESC 
                LIMIT 3
            ''')
            stats['struggling_commands'] = cursor.fetchall()
            
            return stats
            
        except Exception as e:
            print(f"❌ Failed to get learning stats: {e}")
            return {}
    
    def optimize_database(self):
        """Optimize database by removing old unsuccessful patterns"""
        try:
            # Remove very old unsuccessful attempts (older than 30 days)
            self.conn.execute('''
                DELETE FROM actions 
                WHERE success_rate < 0.2 
                AND datetime(last_used) < datetime('now', '-30 days')
            ''')
            
            # Remove old UI patterns (older than 60 days)
            self.conn.execute('''
                DELETE FROM ui_patterns 
                WHERE datetime(last_verified) < datetime('now', '-60 days')
            ''')
            
            # Remove old context records (older than 14 days)
            self.conn.execute('''
                DELETE FROM command_context 
                WHERE datetime(timestamp) < datetime('now', '-14 days')
            ''')
            
            deleted = self.conn.total_changes
            self.conn.commit()
            
            if deleted > 0:
                print(f"🧹 Database optimized - removed {deleted} old records")
            
        except Exception as e:
            print(f"❌ Database optimization failed: {e}")
    
    def export_learning_data(self, filename: str = 'eva_learning_backup.json'):
        """Export learning data for backup"""
        try:
            # Get all learning data
            cursor = self.conn.execute('SELECT * FROM actions')
            actions = [dict(zip([col[0] for col in cursor.description], row)) for row in cursor.fetchall()]
            
            cursor = self.conn.execute('SELECT * FROM ui_patterns')
            ui_patterns = [dict(zip([col[0] for col in cursor.description], row)) for row in cursor.fetchall()]
            
            backup_data = {
                'actions': actions,
                'ui_patterns': ui_patterns,
                'export_date': datetime.now().isoformat()
            }
            
            with open(filename, 'w') as f:
                json.dump(backup_data, f, indent=2)
            
            print(f"💾 Learning data exported to {filename}")
            return True
            
        except Exception as e:
            print(f"❌ Export failed: {e}")
            return False
    
    def close(self):
        """Close database connection"""
        try:
            self.conn.close()
            print("🔒 Learning database closed")
        except Exception as e:
            print(f"❌ Database close error: {e}")
