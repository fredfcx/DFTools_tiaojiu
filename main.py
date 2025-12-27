import time
import threading
import sys
import csv
import os
from pynput import keyboard
from pynput.keyboard import Key, Listener as KeyboardListener
from pynput.mouse import Button, Controller as MouseController
import tkinter as tk
from tkinter import ttk, messagebox
from tkinter import font as tkfont
import webbrowser

try:
    import pyi_splash
    pyi_splash.close()
except ImportError:
    pass

def get_path(relative_path):
    try:
        base_path = sys._MEIPASS # pyinstaller打包后的路径
    except AttributeError:
        base_path = os.path.abspath(".") # 当前工作目录的路径
 
    return os.path.normpath(os.path.join(base_path, relative_path)) # 返回实际路径

class SimpleAutoClicker:
    def __init__(self, status_callback=None):
        self.mouse = MouseController()
        self.is_clicking = False
        self.click_duration = 4.02
        self.listener = None
        self.listening = False
        self.status_callback = status_callback
        
        self.alt_pressed = False
        self.f10_pressed = False
        self.hotkey_pressed = False
        
        self.last_action_time = None
        
    def on_press(self, key):
        """键盘按下事件处理"""
        try:
            if key == Key.esc:
                if self.status_callback:
                    self.status_callback("已按ESC键，点击器停止")
                return False
            
            if key == Key.alt or key == Key.alt_l or key == Key.alt_r:
                self.alt_pressed = True
            elif key == Key.f10:
                self.f10_pressed = True
            
            if self.alt_pressed and self.f10_pressed and not self.hotkey_pressed:
                self.hotkey_pressed = True
                self.perform_click()
                
        except AttributeError:
            pass
        return True
    
    def on_release(self, key):
        """键盘释放事件处理"""
        try:
            if key == Key.alt or key == Key.alt_l or key == Key.alt_r:
                self.alt_pressed = False
                self.hotkey_pressed = False
            elif key == Key.f10:
                self.f10_pressed = False
                self.hotkey_pressed = False
        except AttributeError:
            pass
    
    def perform_click(self):
        """执行点击操作"""
        if not self.is_clicking:
            self.is_clicking = True
            self.last_action_time = time.time()
            
            if self.status_callback:
                self.status_callback(f"开始点击: 按住鼠标左键 {self.click_duration:.2f} 秒")
            
            click_thread = threading.Thread(target=self._click_action)
            click_thread.daemon = True
            click_thread.start()
    
    def _click_action(self):
        """实际的点击动作"""
        try:
            self.mouse.press(Button.left)
            time.sleep(self.click_duration+0.02)
            self.mouse.release(Button.left)
            
            if self.status_callback:
                self.status_callback(f"点击完成: 已按住鼠标左键 {self.click_duration:.2f} 秒")
            
        except Exception as e:
            if self.status_callback:
                self.status_callback(f"执行点击时出错: {e}")
        finally:
            self.is_clicking = False
    
    def start_listening(self):
        """开始监听键盘事件"""
        if not self.listening:
            self.listener = KeyboardListener(on_press=self.on_press, on_release=self.on_release)
            self.listener.daemon = True
            self.listener.start()
            self.listening = True
            if self.status_callback:
                self.status_callback("已开始监听键盘，按 Alt+F10 触发点击，按 ESC 停止")
            return True
        return False
    
    def stop_listening(self):
        """停止监听键盘事件"""
        if self.listening and self.listener:
            self.listener.stop()
            self.listening = False
            if self.status_callback:
                self.status_callback("已停止监听键盘")
            return True
        return False
    
    def set_duration(self, duration):
        """设置点击持续时间"""
        try:
            self.click_duration = float(duration)
            if self.status_callback:
                self.status_callback(f"点击持续时间已设置为: {self.click_duration:.2f} 秒")
            return True
        except ValueError:
            if self.status_callback:
                self.status_callback("错误: 持续时间必须是数字")
            return False


class AutoClickerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("DeltaTools 调酒辅助器 V1.0")
        self.root.geometry("580x500")
        self.root.resizable(False, False)
        
        # 设置窗口图标
        try:
            self.root.iconbitmap(get_path("assets/icon.ico"))
        except:
            pass
        
        # 颜色映射字典
        self.color_map = {
            "4": "purple",   # 紫色
            "5": "gold",     # 金色
            "6": "red"       # 红色
        }
        
        # 品质映射字典
        self.quality_map = {
            "4": "紫",
            "5": "金", 
            "6": "红"
        }
        
        # 存储wine.csv的数据
        self.wine_data = []
        
        # 加载wine.csv数据
        self.load_wine_data()
        
        # 创建调酒辅助器实例
        self.clicker = SimpleAutoClicker(status_callback=self.update_status)
        
        # 设置UI样式
        self.setup_styles()
        
        # 创建UI组件
        self.create_widgets()
        
        # 初始化状态
        if self.wine_data:
            self.update_status(f"已加载 {len(self.wine_data)} 个配置项目")
        else:
            self.update_status("点击器已就绪，但未找到wine.csv配置文件")
        
        # 处理窗口关闭事件
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
    
    def load_wine_data(self):
        """加载wine.csv文件数据"""
        try:
            csv_file = "wine.csv"
            if os.path.exists(csv_file):
                with open(csv_file, 'r', encoding='utf-8') as file:
                    csv_reader = csv.reader(file)
                    for row in csv_reader:
                        if len(row) >= 3:  # 确保每行至少有3列
                            # 处理每行数据
                            item_name = row[0].strip()
                            color_code = row[1].strip() if len(row) > 1 else "4"
                            duration = row[2].strip() if len(row) > 2 else "4.02"
                            
                            # 颜色名称映射
                            color_name = self.color_map.get(color_code, "black")
                            # 品质名称映射
                            quality_name = self.quality_map.get(color_code, "未知")
                            
                            self.wine_data.append({
                                "name": item_name,
                                "color_code": color_code,
                                "color_name": color_name,
                                "quality_name": quality_name,
                                "duration": duration
                            })
                return True
            else:
                print(f"未找到 {csv_file} 文件")
                return False
        except Exception as e:
            print(f"读取wine.csv文件时出错: {e}")
            return False
    
    def setup_styles(self):
        """设置UI样式"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # 自定义颜色
        self.bg_color = "#f0f0f0"
        self.button_color = "#4a6fa5"
        self.stop_color = "#d9534f"
        self.start_color = "#5cb85c"
        
        self.root.configure(bg=self.bg_color)
    
    def create_widgets(self):
        """创建UI组件"""
        # 标题
        title_frame = tk.Frame(self.root, bg=self.bg_color)
        title_frame.pack(pady=10)
        
        title_label = tk.Label(
            title_frame, 
            text="DeltaTools 调酒辅助器 V1.0", 
            font=("Arial", 20, "bold"),
            bg=self.bg_color,
            fg="#333"
        )
        title_label.pack()
        
        # 说明标签
        desc_label = tk.Label(
            self.root,
            text="使用 Alt+F10 触发点击，按 ESC 键停止监听",
            font=("Arial", 10),
            bg=self.bg_color,
            fg="#666"
        )
        desc_label.pack(pady=5)
        
        # 设置框架
        settings_frame = tk.LabelFrame(
            self.root, 
            text="设置", 
            font=("Arial", 12, "bold"),
            bg=self.bg_color,
            padx=15,
            pady=15
        )
        settings_frame.pack(pady=15, padx=20, fill="x")
        
        # 配置选择下拉框
        config_frame = tk.Frame(settings_frame, bg=self.bg_color)
        config_frame.pack(fill="x", pady=(0, 10))
        
        config_label = tk.Label(
            config_frame,
            text="选择配置:",
            font=("Arial", 11),
            bg=self.bg_color,
            width=15,
            anchor="w"
        )
        config_label.pack(side="left")
        
        # 创建下拉框
        self.config_var = tk.StringVar()
        self.config_combo = ttk.Combobox(
            config_frame,
            textvariable=self.config_var,
            font=("Arial", 11),
            width=25,
            state="readonly"
        )
        self.config_combo.pack(side="left", padx=5)
        
        # 颜色显示标签
        self.color_label = tk.Label(
            config_frame,
            text="品质:",
            font=("Arial", 11, "bold"),
            bg=self.bg_color,
            width=8
        )
        self.color_label.pack(side="left", padx=(10, 0))
        
        # 绑定选择事件
        self.config_combo.bind("<<ComboboxSelected>>", self.on_config_selected)
        
        # 如果有配置数据，填充下拉框
        if self.wine_data:
            config_names = [item["name"] for item in self.wine_data]
            self.config_combo["values"] = config_names
            # 设置默认选择第一项
            if config_names:
                self.config_combo.current(0)
                # 这里我们需要稍后调用，等所有组件都创建完毕
                self.root.after(100, self.initialize_first_config)
        
        # 摇晃时长设置
        duration_frame = tk.Frame(settings_frame, bg=self.bg_color)
        duration_frame.pack(fill="x", pady=5)
        
        duration_label = tk.Label(
            duration_frame,
            text="摇晃时长 (秒):",
            font=("Arial", 11),
            bg=self.bg_color,
            width=15,
            anchor="w"
        )
        duration_label.pack(side="left")
        
        self.duration_var = tk.StringVar(value="4.02")
        self.duration_entry = ttk.Entry(
            duration_frame,
            textvariable=self.duration_var,
            font=("Arial", 11),
            width=15
        )
        self.duration_entry.pack(side="left", padx=5)
        
        set_duration_btn = ttk.Button(
            duration_frame,
            text="设置",
            command=self.set_duration,
            width=8
        )
        set_duration_btn.pack(side="left")
        
        # 控制按钮框架
        control_frame = tk.Frame(self.root, bg=self.bg_color)
        control_frame.pack(pady=20)
        
        # 添加"测试点击"按钮
        test_click_btn = ttk.Button(
            control_frame,
            text="测试点击(仅为测试)",
            command=self.test_click,
            width=12
        )
        # test_click_btn.pack(side="left", padx=5)
        
        self.start_btn = ttk.Button(
            control_frame,
            text="开始监听",
            command=self.start_listening,
            width=12
        )
        self.start_btn.pack(side="left", padx=5)
        
        self.stop_btn = ttk.Button(
            control_frame,
            text="停止监听",
            command=self.stop_listening,
            width=12,
            state="disabled"
        )
        self.stop_btn.pack(side="left", padx=5)
        
        # 状态显示框架
        status_frame = tk.LabelFrame(
            self.root, 
            text="状态", 
            font=("Arial", 12, "bold"),
            bg=self.bg_color,
            padx=15,
            pady=10
        )
        status_frame.pack(pady=15, padx=20, fill="both", expand=True)
        
        # 状态文本区域
        self.status_text = tk.Text(
            status_frame,
            height=8,
            width=50,
            font=("Consolas", 9),
            bg="#fafafa",
            fg="#333",
            relief="flat",
            wrap="word"
        )
        self.status_text.pack(fill="both", expand=True)
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(self.status_text)
        scrollbar.pack(side="right", fill="y")
        self.status_text.config(yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.status_text.yview)
        
        # 禁用文本编辑
        self.status_text.config(state="normal")
        self.status_text.insert("1.0", "状态信息将显示在这里...\n")
        self.status_text.config(state="disabled")
        
        # 底部信息
        bottom_frame = tk.Frame(self.root, bg=self.bg_color)
        bottom_frame.pack(side="bottom", fill="x", pady=(0, 10))
        
        # 配置文件信息
        config_info = tk.Label(
            bottom_frame,
            text=f"已加载配置: {len(self.wine_data)} 个项目",
            font=("Arial", 9),
            bg=self.bg_color,
            fg="#666"
        )
        config_info.pack()
        
        # 帮助链接
        help_frame = tk.Frame(bottom_frame, bg=self.bg_color)
        help_frame.pack(pady=5)
        
        help_label = tk.Label(
            help_frame,
            text="关于",
            font=("Arial", 9),
            bg=self.bg_color,
            fg="#4a6fa5",
            cursor="hand2"
        )
        help_label.pack(side="left")
        help_label.bind("<Button-1>", self.show_help)
        
        sep_label = tk.Label(
            help_frame,
            text=" | ",
            font=("Arial", 9),
            bg=self.bg_color,
            fg="#666"
        )
        sep_label.pack(side="left")
        
        help_label_2 = tk.Label(
            help_frame,
            text="对特饮名称有疑问？",
            font=("Arial", 9),
            bg=self.bg_color,
            fg="#4a6fa5",
            cursor="hand2"
        )
        help_label_2.pack(side="left")
        help_label_2.bind("<Button-1>", self.open_url)
        
        sep_label = tk.Label(
            help_frame,
            text=" | ",
            font=("Arial", 9),
            bg=self.bg_color,
            fg="#666"
        )
        sep_label.pack(side="left")
        
        reload_label = tk.Label(
            help_frame,
            text="重新加载配置",
            font=("Arial", 9),
            bg=self.bg_color,
            fg="#4a6fa5",
            cursor="hand2"
        )
        reload_label.pack(side="left")
        reload_label.bind("<Button-1>", self.reload_config)
    
    def initialize_first_config(self):
        """初始化第一个配置项"""
        if self.wine_data:
            self.on_config_selected(None)
    
    def on_config_selected(self, event):
        """当下拉框选择改变时调用"""
        selected_name = self.config_var.get()
        if selected_name:
            # 查找选中的配置
            for item in self.wine_data:
                if item["name"] == selected_name:
                    # 更新颜色标签
                    color_name = item["color_name"]
                    quality_name = item["quality_name"]
                    self.color_label.config(
                        text=f"品质: {quality_name}",
                        fg=color_name
                    )
                    
                    # 更新时长输入框
                    self.duration_var.set(item["duration"])
                    
                    # 自动设置点击器时长
                    self.set_duration()
                    
                    # 更新状态
                    self.update_status(f"已选择配置: {selected_name} (时长: {item['duration']}秒, 品质: {quality_name})")
                    break
    
    def set_duration(self):
        """设置点击持续时间"""
        try:
            duration = float(self.duration_var.get())
            if duration <= 0:
                self.update_status("错误: 持续时间必须大于0")
                return
                
            if self.clicker.set_duration(duration):
                self.update_status(f"点击持续时间已设置为: {duration:.2f} 秒")
        except ValueError:
            self.update_status("错误: 持续时间必须是数字")
    
    def test_click(self):
        """测试点击功能"""
        if self.clicker.is_clicking:
            self.update_status("错误: 点击器正在运行中，请等待完成")
            return
            
        try:
            duration = float(self.duration_var.get())
            if duration <= 0:
                self.update_status("错误: 持续时间必须大于0")
                return
                
            # 创建临时点击器线程
            def test_click_action():
                self.update_status(f"测试点击开始: 按住鼠标左键 {duration:.2f} 秒")
                mouse = MouseController()
                mouse.press(Button.left)
                time.sleep(duration+0.02)
                mouse.release(Button.left)
                self.update_status(f"测试点击完成: 已按住鼠标左键 {duration:.2f} 秒")
            
            test_thread = threading.Thread(target=test_click_action)
            test_thread.daemon = True
            test_thread.start()
            
        except ValueError:
            self.update_status("错误: 持续时间必须是数字")
    
    def start_listening(self):
        """开始监听键盘"""
        if self.clicker.start_listening():
            self.start_btn.config(state="disabled")
            self.stop_btn.config(state="normal")
    
    def stop_listening(self):
        """停止监听键盘"""
        if self.clicker.stop_listening():
            self.start_btn.config(state="normal")
            self.stop_btn.config(state="disabled")
    
    def update_status(self, message):
        """更新状态信息"""
        self.status_text.config(state="normal")
        
        # 如果行数太多，清除一些旧的消息
        line_count = int(self.status_text.index('end-1c').split('.')[0])
        if line_count > 50:
            self.status_text.delete("1.0", "20.0")
        
        # 添加时间戳和新消息
        timestamp = time.strftime("%H:%M:%S")
        self.status_text.insert("end", f"[{timestamp}] {message}\n")
        
        # 滚动到底部
        self.status_text.see("end")
        self.status_text.config(state="disabled")
        
        # 更新窗口标题显示最新状态
        if "开始点击" in message:
            self.root.title(f"DeltaTools 调酒辅助器 V1.0 - 点击中...")
        elif "点击完成" in message:
            self.root.title(f"DeltaTools 调酒辅助器 V1.0 - 就绪")
        elif "开始监听" in message:
            self.root.title(f"DeltaTools 调酒辅助器 V1.0 - 监听中")
        elif "停止监听" in message:
            self.root.title(f"DeltaTools 调酒辅助器 V1.0 - 已停止")
        elif "测试点击" in message:
            self.root.title(f"DeltaTools 调酒辅助器 V1.0 - 测试中...")
    
    def reload_config(self, event=None):
        """重新加载配置文件"""
        # 清空现有数据
        self.wine_data.clear()
        
        # 重新加载
        if self.load_wine_data():
            # 更新下拉框
            config_names = [item["name"] for item in self.wine_data]
            self.config_combo["values"] = config_names
            
            if config_names:
                self.config_combo.current(0)
                # 使用after延迟调用，确保UI已更新
                self.root.after(100, lambda: self.on_config_selected(None))
                self.update_status(f"配置已重新加载，共 {len(self.wine_data)} 个项目")
            else:
                self.update_status("配置已重新加载，但未找到有效数据")
        else:
            self.update_status("错误: 无法加载配置文件")
    
    def open_url(self, event=None):
        """打开网页链接"""
        webbrowser.open("https://www.kkrb.net/?viewpage=view%2Fact%2Fdrink_preparation", new=0)
        self.update_status("已打开 kkrb.net 特饮配方页面")
        
    def show_help(self, event=None):
        """显示帮助信息"""
        help_text = """DeltaTools 调酒辅助器 V1.0

功能说明:
1. 从下拉框选择预设配置，或手动输入摇晃时长
2. 点击"设置"按钮应用时长设置
3. 点击"测试点击"可以立即测试点击功能
4. 点击"开始监听" - 开始监听键盘热键
5. 按下 Alt+F10 - 触发自动点击
6. 按下 ESC - 停止监听

配置文件说明:
- 程序会读取同目录下的 wine.csv 文件
- 文件格式: 名称,品质代码,时长(秒)
- 品质代码: 4=紫色, 5=金色, 6=红色
- 示例: 雷斯舞步,6,2.1

使用提示:
- 确保程序窗口不在前台时热键也能工作
- 点击时长支持小数(如0.5, 1.25, 2.0等)
- 点击过程中程序会显示状态更新

注: 特别感谢 kkrb.net - "三角洲行动一图流 - 特饮调制饮品配方"
本程序数据均来源于 kkrb.net - "三角洲行动一图流 - 特饮调制饮品配方",如有数据偏差请以网站为准
本程序已在GitHub开源 https://github.com/fredfcx/DFTools_tiaojiu https://github.com/fredfcx/DFTools_tiaojiu.git"""
        
        messagebox.showinfo("关于调酒辅助器", help_text)
    
    def on_closing(self):
        """处理窗口关闭事件"""
        if messagebox.askokcancel("退出", "确定要退出调酒辅助器吗？"):
            # 停止监听器
            self.clicker.stop_listening()
            self.root.destroy()


def main():
    """主函数"""
    root = tk.Tk()
    app = AutoClickerGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()