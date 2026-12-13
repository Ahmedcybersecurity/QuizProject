"""Quiz Question Bank and Attempt Scoring | run: python quiz_app.py | Rule: wrong = -0.25 marks, pass = 50%.
Classes: Question(ABC) <- MCQQuestion, TrueFalseQuestion (+ReportMixin mixin); QuestionBank; Result; QuizApp(tk.Tk)"""
import csv
import json
import tkinter as tk
from abc import ABC, abstractmethod
from functools import wraps
from tkinter import messagebox

PASS_MARK, NEG, calls = 50, 0.25, 0                         # variables (calls = global counter)
GRADES = (("A", 80), ("B", 65), ("C", 50))                  # tuple of (grade, minimum %)
TRUE_WORDS, FALSE_WORDS = {"true", "t", "yes", "y"}, {"false", "f", "no", "n"}   # sets
FILE, HEADER = "quiz_data.csv", ["type", "text", "category", "marks", "options", "correct"]
JSON_FILE = "quiz_data.json"
FIELDS = [("Question text", "text"), ("Category", "cat"), ("Options a|b|c (blank = True/False)", "opt"),
          ("Correct (number or True/False)", "cor"), ("Marks", "marks"), ("Student name", "name"),
          ("Answers (comma separated)", "ans")]
SAMPLE = [["MCQ", "What does __init__ do?", "Classes", 1, "Deletes|Initializes|Copies|Closes", 2],
          ["MCQ", "Which module provides abc?", "Abstraction", 1, "math|abc|os|random", 2],
          ["TF", "Python supports multiple inheritance", "Inheritance", 1, "", True],
          ["TF", "Python overloads methods by name", "Polymorphism", 1, "", False]]
class InvalidInput(Exception): pass
def logged(func):                                           # custom decorator
    @wraps(func)
    def wrapper(*args, **kwargs):
        global calls                                        # global keyword
        calls += 1
        return func(*args, **kwargs)
    return wrapper

def to_int(raw, name):                                      # data type conversion + exception
    try: return int(str(raw).strip())
    except ValueError: raise InvalidInput(f"{name} must be a whole number, you typed '{raw}'") from None
def ranked(results, rank=1):                                # recursion
    return [] if not results else [f"{rank}. {results[0]}"] + ranked(results[1:], rank + 1)
class ReportMixin:                                          # mixin class
    def report_line(self): return f"{self} | {self.marks} mark(s)"

class Question(ABC):                                        # abstract base class
    def __init__(self, text, correct, category="General", marks=1):   # default arguments
        if not str(text).strip(): raise InvalidInput("Question text cannot be empty")
        self._text, self.category = str(text).strip(), str(category).strip() or "General"  # protected, public
        self.__correct, self.marks = correct, marks         # private attribute, validated property
    text, correct = property(lambda s: s._text), property(lambda s: s.__correct)   # read-only properties
    @property
    def marks(self): return self.__marks
    @marks.setter
    def marks(self, value):                                 # validation
        value = to_int(value, "Marks")
        if value <= 0: raise InvalidInput("Marks must be greater than 0")
        self.__marks = value
    def __str__(self): return f"[{self.category}] {self._text}"     # __str__
    def check(self, raw): return self.parse(raw) == self.__correct
    @abstractmethod
    def parse(self, raw): ...
    @abstractmethod
    def row(self): ...

class MCQQuestion(Question, ReportMixin):                   # multiple inheritance
    code = "MCQ"                                            # class attribute
    def __init__(self, text, options, correct, category="General", marks=1):
        options, correct = tuple(o.strip() for o in options), to_int(correct, "Correct option")   # tuple
        if len(options) < 2 or "" in options or not 1 <= correct <= len(options):
            raise InvalidInput("Need 2+ options and a correct number in range")
        super().__init__(text, correct, category, marks)    # super()
        self._options = options
    def __str__(self):                                      # overriding __str__
        return super().__str__() + "\n     " + "  ".join(f"{i}) {o}" for i, o in enumerate(self._options, 1))
    def parse(self, raw):                                   # overriding
        choice = to_int(raw, "Answer")
        if not 1 <= choice <= len(self._options): raise InvalidInput(f"Answer must be 1 to {len(self._options)}")
        return choice
    def row(self): return [self.code, self.text, self.category, self.marks, "|".join(self._options), self.correct]

class TrueFalseQuestion(Question, ReportMixin):
    code = "TF"
    def __init__(self, text, correct, category="General", marks=1):
        super().__init__(text, self.to_bool(correct), category, marks)
    @staticmethod
    def to_bool(raw):                                       # static method + set membership
        word = str(raw).strip().lower()
        if word in TRUE_WORDS | FALSE_WORDS: return word in TRUE_WORDS
        raise InvalidInput(f"'{raw}' is not True or False")
    def __str__(self): return super().__str__() + "\n     True or False"    # overriding __str__
    def parse(self, raw): return self.to_bool(raw)          # overriding
    def row(self): return [self.code, self.text, self.category, self.marks, "", self.correct]

def build(row):                                             # factory function
    return (MCQQuestion(row["text"], row["options"].split("|"), row["correct"], row["category"], row["marks"])
            if row["type"] == "MCQ" else TrueFalseQuestion(row["text"], row["correct"], row["category"], row["marks"]))

class QuestionBank:
    def __init__(self): self.items = []
    def __len__(self): return len(self.items)              # dunder method
    @logged
    def add(self, question): self.items.append(question)
    def find(self, category=None):                          # optional argument = overloading
        return [q for q in self.items if category in (None, q.category)]
    @logged
    def save(self):
        with open(FILE, "w", newline="", encoding="utf-8") as f:    # file write
            csv.writer(f).writerows([HEADER] + [q.row() for q in self.items])
    @logged
    def load(self):
        with open(FILE, newline="", encoding="utf-8") as f:         # file read
            self.items = [build(r) for r in csv.DictReader(f)]
    @logged
    def save_json(self, path=JSON_FILE):
        with open(path, "w", encoding="utf-8") as f:                # JSON write
            json.dump([dict(zip(HEADER, q.row())) for q in self.items], f, indent=2)
    @logged
    def load_json(self, path=JSON_FILE):
        with open(path, encoding="utf-8") as f:                     # JSON read
            self.items = [build(r) for r in json.load(f)]

class Result:
    def __init__(self, name, score, total): self.name, self.score, self.total = name, score, total
    @property
    def percent(self): return round(self.score / self.total * 100, 1)
    @classmethod
    def from_answers(cls, name, questions, answers):        # classmethod
        if not name.strip() or not questions or len(answers) != len(questions):
            raise InvalidInput(f"Need a name, questions and {len(questions)} comma-separated answers")
        score = 0.0
        for q, raw in zip(questions, answers):              # zip
            if raw: score += q.marks if q.check(raw) else -NEG * q.marks    # blank = skipped
        return cls(name.strip(), max(score, 0), sum(q.marks for q in questions))
    def __str__(self):
        grade = next((g for g, low in GRADES if self.percent >= low), "F")  # generator + next()
        return f"{self.name}: {self.score}/{self.total} ({self.percent}%) Grade {grade} {'PASS' if self.percent >= PASS_MARK else 'FAIL'}"
    def __lt__(self, other): return self.percent < other.percent    # operator overloading

class QuizApp(tk.Tk):                                       # GUI: labels, entries, buttons
    def __init__(self):
        super().__init__()
        self.title("Quiz Question Bank and Attempt Scoring")
        self.bank, self.results, self.e = QuestionBank(), [], {}
        for r, (label, key) in enumerate(FIELDS):           # for loop + tuple unpacking
            tk.Label(self, text=label).grid(row=r, column=0, sticky="w", padx=8)
            self.e[key] = tk.Entry(self, width=60)
            self.e[key].grid(row=r, column=1, pady=2)
        self.e["marks"].insert(0, "1")
        acts = [("Add question", self.add), ("Show questions", lambda: self.write(self.listing())),
                ("Take quiz", self.quiz), ("Leaderboard", self.board), ("Save", self.save), ("Load", self.load),
                ("Save JSON", self.save_json), ("Load JSON", self.load_json)]
        for i, (text, act) in enumerate(acts):
            tk.Button(self, text=text, width=18, command=lambda a=act: self.safe(a)).grid(
                row=len(FIELDS) + i // 3, column=i % 3, pady=4)
        self.out = tk.Text(self, height=12, width=90)
        self.out.grid(row=len(FIELDS) + 3, column=0, columnspan=2)
        self.safe(self.load)
    def safe(self, action):                                 # exception handling for buttons
        try: action()
        except (InvalidInput, OSError, KeyError, ValueError) as err: messagebox.showerror("Problem", str(err))
    def write(self, text): self.out.delete("1.0", tk.END); self.out.insert(tk.END, text)
    def listing(self):
        return "\n".join(f"Q{i}. {q.report_line()}" for i, q in enumerate(self.bank.find(), 1)) or "No questions yet."
    def add(self):
        f = {k: w.get().strip() for k, w in self.e.items()}   # dict comprehension
        q = (MCQQuestion(f["text"], f["opt"].split("|"), f["cor"], f["cat"], f["marks"]) if f["opt"]
             else TrueFalseQuestion(f["text"], f["cor"], f["cat"], f["marks"]))     # if-else expression
        self.bank.add(q)
        self.write(f"Added!\n{self.listing()}")
    def quiz(self):
        answers = [a.strip() for a in self.e["ans"].get().split(",")]
        self.results.append(Result.from_answers(self.e["name"].get(), self.bank.find(), answers))
        self.write(f"Result -> {self.results[-1]}")
    def board(self):
        scores = list(map(lambda r: r.percent, self.results))  # map + lambda
        avg = round(sum(scores) / len(scores), 1) if scores else 0
        self.write("\n".join(ranked(sorted(self.results, reverse=True))) + f"\n\nAverage: {avg}%")
    def save(self):
        self.bank.save()
        self.write(f"Saved {len(self.bank)} questions to {FILE}")
    def save_json(self):
        self.bank.save_json()
        self.write(f"Saved {len(self.bank)} questions to {JSON_FILE} (JSON)")
    def load_json(self):
        self.bank.load_json()
        self.write(f"Loaded {len(self.bank)} questions from {JSON_FILE} (JSON)")
    def load(self):
        try:
            self.bank.load()
            self.write(f"Loaded {len(self.bank)} questions from {FILE}")
        except FileNotFoundError:                           # no file yet -> sample data
            self.bank.items = [build(dict(zip(HEADER, r))) for r in SAMPLE]   # zip
            self.write("No saved file yet. Loaded sample data")

def main():
    print("MRO of MCQQuestion:", [c.__name__ for c in MCQQuestion.__mro__])
    while True:                                             # while loop
        command = input("Type gui or exit: ").strip().lower()
        if not command: continue                            # continue
        if command == "exit": print(f"Bye! Backend calls: {calls}"); break     # break
        if command == "gui": QuizApp().mainloop()

if __name__ == "__main__": main()
