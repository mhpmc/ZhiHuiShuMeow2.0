"""终端版小助手：菜单选课、刷课、AI 答题。

和 UI 共用 worker.py 的协议；卡住/超时/异常都会打印明确的喵喵提示。
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import ai

HERE = Path(__file__).resolve().parent
PYTHON = sys.executable
WORKER = str(HERE / 'worker.py')
RUNNER = str(HERE / 'run.py')
VERSION = '2.2'

CHECK = '[x]'
UNCHECK = '[ ]'


def ask(prompt, default=''):
    try:
        value = input(prompt).strip()
    except EOFError:
        return default
    return value or default


class Terminal:
    def __init__(self):
        self.courses = []          # {source,id,name,brush}
        self.homeworks = []        # {course_id,course_name,homework_id,title,status,selectable}
        self.selected = set()      # 选中的刷课课程下标
        self.config = ai.load_config()
        self.auto_mode = False     # 一键作业时自动提交，不再逐题问

    # ---------- 基础 ----------
    def pause(self):
        ask('\n喵~ 按回车回菜单…')

    def fail(self, text):
        print(f'喵…出错了：{text}')

    def stream(self, args, on_event=None):
        """跑一个子进程，逐行处理 JSON 事件；返回是否正常结束。"""
        env = dict(os.environ)
        env['PYTHONUTF8'] = '1'
        env['PYTHONIOENCODING'] = 'utf-8'
        try:
            proc = subprocess.Popen(
                args, cwd=str(HERE), env=env, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, stdin=subprocess.PIPE,
                text=True, encoding='utf-8', errors='replace', bufsize=1)
        except Exception as error:
            self.fail(f'启动子进程失败（{type(error).__name__}: {error}）')
            return False

        saw_data = False
        try:
            for line in proc.stdout:
                text = line.rstrip('\r\n')
                if not text:
                    continue
                if not text.startswith('{'):
                    print('  ' + text)
                    continue
                try:
                    data = json.loads(text)
                except Exception:
                    print('  ' + text)
                    continue
                event = data.get('event')
                saw_data = True
                if event == 'log':
                    print('  ' + str(data.get('text', '')))
                elif event == 'error':
                    self.fail(data.get('message', '未知错误'))
                elif on_event and event != 'await':
                    on_event(proc, event, data)
        except KeyboardInterrupt:
            print('\n喵…收到中断，先停下喵～')
            try:
                proc.kill()
            except Exception:
                pass
            return False
        finally:
            try:
                proc.stdin.close()
            except Exception:
                pass
        code = proc.wait()
        if code != 0 and not saw_data:
            self.fail(f'子进程异常退出（退出码 {code}），可能是登录超时、网络问题或页面改版喵')
            return False
        return code == 0

    # ---------- 课程 ----------
    def read_courses(self):
        self.courses = []
        self.selected.clear()
        print('喵…正在读取课程，浏览器会弹出来，需要登录就扫码喵～')

        def on_event(proc, event, data):
            if event == 'courses':
                smart = data.get('smart') or []
                flip = data.get('flip') or []
                self.courses = (
                    [{'source': '智慧课程', 'id': c['id'], 'name': c['name'], 'brush': False}
                     for c in smart] +
                    [{'source': '翻转课', 'id': c['id'], 'name': c['name'], 'brush': False}
                     for c in flip])
                self._print_courses()

        # 只等 2 分钟登录：翻转课会先出来，智慧课程能等到就等，超时也不卡死。
        ok = self.stream([PYTHON, WORKER, 'list', '--show', '--timeout', '120'], on_event)
        if not self.courses:
            self.fail('没读到任何课程。可能是登录超时/被风控，重试一次，或检查网络喵')
            return
        if not ok:
            print('喵…智慧课程没等到登录，先用手上的翻转课喵～')

    def _print_courses(self):
        print(f'\n喵~(๑＞ڡ＜)☆ 读到 {len(self.courses)} 门课：')
        for index, course in enumerate(self.courses, 1):
            print(f'  {index:>2}. {CHECK if index - 1 in self.selected else UNCHECK} '
                  f'[{course["source"]}] {course["name"]}')

    def select_courses(self):
        if not self.courses:
            self.fail('还没读课程，先按 1 读取课程喵～')
            return
        raw = ask('输入要刷的课程编号（逗号分隔；all=全选，none=清空，回车=不变）喵：')
        if not raw:
            return
        if raw.lower() == 'all':
            self.selected = set(range(len(self.courses)))
        elif raw.lower() == 'none':
            self.selected.clear()
        else:
            picked = set()
            for part in raw.replace('，', ',').split(','):
                part = part.strip()
                if part.isdigit() and 1 <= int(part) <= len(self.courses):
                    picked.add(int(part) - 1)
                elif part:
                    print(f'  喵…忽略无效编号：{part}')
            self.selected = picked
        print('已选：' + ('、'.join(self.courses[i]['name'] for i in sorted(self.selected))
                         if self.selected else '（空）'))

    def brush(self):
        if not self.courses:
            self.fail('还没读课程，先按 1 喵～')
            return
        if not self.selected:
            self.fail('还没选课，先按 2 选课喵～')
            return
        args = [PYTHON, RUNNER]
        smart = [self.courses[i]['id'] for i in self.selected
                 if self.courses[i]['source'] == '智慧课程']
        flip = [self.courses[i]['id'] for i in self.selected
                if self.courses[i]['source'] == '翻转课']
        if smart:
            for cid in smart:
                args += ['--course', cid]
        else:
            args += ['--no-smart']
        if flip:
            for cid in flip:
                args += ['--flip-course', cid]
        else:
            args += ['--no-flip']
        print('喵~ 开始刷课，日志会实时滚出来喵～')
        self.stream(args)

    # ---------- 作业 / AI ----------
    def _fetch_homework(self, course):
        found = []

        def on_event(proc, event, data):
            if event == 'homework':
                for item in data.get('items') or []:
                    if item.get('status') != 1:
                        continue
                    found.append({
                        'course_id': course['id'], 'course_name': course['name'],
                        'homework_id': item['homework_id'], 'title': item['title'],
                        'status': item.get('status'),
                    })

        print(f'喵…正在读「{course["name"]}」的作业/测验…')
        self.stream([PYTHON, WORKER, 'homework', '--course', course['id']], on_event)
        return found[-50:]

    def read_homework(self):
        if not self.courses:
            self.fail('还没读课程，先按 1 喵～')
            return
        raw = ask('输入要查作业的课程编号（见课程列表）喵：')
        if not raw.isdigit() or not (1 <= int(raw) <= len(self.courses)):
            self.fail('编号不对喵…')
            return
        course = self.courses[int(raw) - 1]
        self.homeworks = self._fetch_homework(course)
        if not self.homeworks:
            self.fail('没读到未完成的作业/测验（也可能已经做完了喵）')
            return
        print(f'\n喵~ 「{course["name"]}」未完成 {len(self.homeworks)} 条：')
        for index, item in enumerate(self.homeworks, 1):
            print(f'  {index:>2}. {item["title"]}')

    def _ask_deepseek(self, questions, course_name):
        key = self.config.get('deepseek_api_key', '')
        if not key:
            key = ask('还没配置 DeepSeek Key，粘贴一个喵（直接回车=取消）：')
            if not key:
                return None
            self.config['deepseek_api_key'] = key
            ai.save_config(self.config)
        prompt = [{'id': str(q['index']), 'type': q.get('type_name', ''),
                   'stem': q.get('content', ''),
                   'options': [{'letter': o['letter'], 'text': o['text']}
                               for o in q.get('options') or []]}
                  for q in questions]
        client = ai.DeepSeek(key, self.config.get('base_url', ai.DEFAULT_BASE),
                             self.config.get('model', ai.DEFAULT_MODEL))
        return client.answer_questions(prompt, course_name)

    def _handle_questions(self, proc, data):
        questions = data.get('questions') or []
        course_name = data.get('title', '')
        print(f'\n喵~ 抓到 {len(questions)} 道题，正在问 DeepSeek…')
        try:
            answers = self._ask_deepseek(questions, course_name)
        except ai.AiError as error:
            self.fail(f'AI 答题失败：{error}')
            proc.stdin.write(json.dumps({'action': 'skip'}) + '\n')
            proc.stdin.flush()
            return
        if answers is None:
            proc.stdin.write(json.dumps({'action': 'skip'}) + '\n')
            proc.stdin.flush()
            return
        mapping = {}
        for item in answers:
            try:
                mapping[int(item.get('id', -1))] = str(item.get('answer', '')).strip()
            except Exception:
                continue
        print('\n================ AI 答案 ================')
        for question in questions:
            index = question['index']
            print(f"\n{index + 1}. [{question.get('type_name', '')}] {question.get('content', '')}")
            for option in question.get('options') or []:
                print(f"   {option['letter']} {option['text']}")
            print(f"   >>> AI：{mapping.get(index, '（空）')}")
        if self.auto_mode:
            choice = 'y'
            print('\n喵~ 一键作业：自动提交喵～')
        else:
            choice = ask('\n确认提交？[y=提交 / s=仅保存草稿 / 回车=取消] 喵：', 'n').lower()
        action = {'y': 'submit', 's': 'save'}.get(choice, 'skip')
        payload = [{'index': index, 'answer': value}
                   for index, value in mapping.items()]
        proc.stdin.write(json.dumps({'action': action, 'answers': payload},
                                    ensure_ascii=False) + '\n')
        proc.stdin.flush()
        print({'y': '喵~ 提交中…', 's': '喵~ 只保存草稿…'}.get(choice, '喵…已取消'))

    def _answer_item(self, item):
        submitted = [False]

        def on_event(proc, event, data):
            if event == 'questions':
                self._handle_questions(proc, data)
            elif event == 'submitted':
                submitted[0] = True

        self.stream([PYTHON, WORKER, 'answer', '--course', item['course_id'],
                     '--homework', item['homework_id'], '--title', item['title']],
                    on_event)
        return submitted[0]

    def ai_answer(self):
        if not self.homeworks:
            self.fail('还没读作业，先按 4 喵～')
            return
        raw = ask('输入要 AI 答题的编号（见作业列表）喵：')
        if not raw.isdigit() or not (1 <= int(raw) <= len(self.homeworks)):
            self.fail('编号不对喵…')
            return
        item = self.homeworks[int(raw) - 1]
        print(f'喵~ 处理：{item["title"]}（{item["course_name"]}）')
        self._answer_item(item)

    def auto_brush(self):
        """一键刷课：没读课程先读，然后全选并开刷。"""
        if not self.courses:
            self.read_courses()
            if not self.courses:
                return
        self.selected = set(range(len(self.courses)))
        print(f'喵~ 一键刷课：全部 {len(self.courses)} 门课都选上啦，开刷喵～')
        self.brush()

    def auto_homework(self):
        """一键作业：遍历全部课程，找出所有未完成作业/测验，AI 做完并提交。"""
        if not self.courses:
            self.read_courses()
            if not self.courses:
                return
        items = []
        for course in self.courses:
            items.extend(self._fetch_homework(course))
        if not items:
            print('喵~ 没有未完成的作业/测验，全都搞定啦喵～')
            return
        print(f'\n喵~ 共找到 {len(items)} 条未完成的作业/测验：')
        for index, item in enumerate(items, 1):
            print(f'  {index:>2}. [{item["course_name"]}] {item["title"]}')
        if ask('确认全部用 AI 做完并提交？[y/N] 喵：', 'n').lower() != 'y':
            print('喵…已取消，一条也没动喵～')
            return
        try:
            probe = ai.DeepSeek(self.config.get('deepseek_api_key', ''),
                                self.config.get('base_url', ai.DEFAULT_BASE),
                                self.config.get('model', ai.DEFAULT_MODEL))
            probe.test()
        except ai.AiError as error:
            self.fail(f'DeepSeek 现在用不了（{error}），先别一键作业了喵')
            return
        self.auto_mode = True
        done = 0
        try:
            for index, item in enumerate(items, 1):
                print(f'\n[{index}/{len(items)}] {item["course_name"]} / {item["title"]}')
                if self._answer_item(item):
                    done += 1
        finally:
            self.auto_mode = False
        print(f'\n喵~ 一键作业结束：提交成功 {done}/{len(items)} 个喵～')

    # ---------- 菜单 ----------
    def menu(self):
        print(f'''
喵~ 终端小助手 v{VERSION}
  [1] 读取课程
  [2] 选择要刷的课
  [3] 开始刷课
  [4] 读取作业/测验
  [5] AI 答题
  [6] 一键刷课（全部课程）
  [7] 一键作业（全部未完成，AI 提交）
  [0] 退出
''')
        try:
            return input('输入编号喵：').strip()
        except EOFError:
            return '0'

    def run(self):
        while True:
            choice = self.menu()
            if choice == '0':
                print('喵~ 下次见～')
                return
            if choice == '1':
                self.read_courses()
            elif choice == '2':
                self.select_courses()
            elif choice == '3':
                self.brush()
            elif choice == '4':
                self.read_homework()
            elif choice == '5':
                self.ai_answer()
            elif choice == '6':
                self.auto_brush()
            elif choice == '7':
                self.auto_homework()
            else:
                print('喵?！没有这个编号，再选一次喵～')


if __name__ == '__main__':
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            try:
                stream.reconfigure(encoding='utf-8', errors='replace')
            except Exception:
                pass
    try:
        Terminal().run()
    except KeyboardInterrupt:
        print('\n喵…被 Ctrl+C 打断了，先撤喵～')