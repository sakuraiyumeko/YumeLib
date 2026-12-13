import subprocess, os, time


class MenuBase:
    def __init__(self, title="title", subtitle="", content=None):
        self.title = title
        self.subtitle = subtitle
        self.content = content

    @staticmethod
    def _check(var):
        return type_check(var, list)

    def draw_menu(self):
        if self._check(var=self.content):
            line = 0
            width = 50
            sizet = len(self.title)
            if sizet > 40:
                width = sizet + 10
            print("-" * width)
            print("*", self.title.center(width - 2), "*", sep="")
            print("-" * width)
            auto_enter(self.subtitle, width - 15)
            print()
            for lines in self.content:
                print(f"{line+1}. {lines}")
                line += 1
            print("-" * width)


def clear():
    subprocess.run("cls" if os.name == "nt" else "clear", shell=True)


def wait(times, pause=False):
    if not type_check(pause, bool):
        raise TypeError("pause must be a bool.")
    time.sleep(times)
    if pause:
        input("Press Enter to continue.")


def wrong_tips(wait_time=1, content="Invalid input."):
    print(content)
    wait(wait_time, True)
    clear()


def type_check(uncheck, expectation, isstrict=False):
    if not isinstance(expectation, type):
        raise TypeError("expectation must be a type.")
    if type(isstrict) is not bool:
        raise TypeError("isstrict must be a bool.")
    if isstrict is False:
        return isinstance(uncheck, expectation)
    elif isstrict is True:
        return type(uncheck) is expectation


def auto_enter(text, length):
    if not type_check(text, str):
        raise TypeError("text must be a string.")
    if not type_check(length, int, True):
        raise TypeError("length must be a integer.")
    size = len(text)
    if size > length:
        sbt = list(text)
        step = length
        start = 0
        while start < size:
            end = min(start + step, size)
            if end < size:
                pos = end - 1
                while pos > start and sbt[pos] != " ":
                    pos -= 1
                if sbt[pos] == " ":
                    end = pos
            print(text[start:end])
            start = end
            while start < size and sbt[start] == " ":
                start += 1
    else:
        print(f"{text}")


def dict_reverse(dictionary):
    if not type_check(dictionary, dict, True):
        raise TypeError("dictionary must be a dict.")
    return {v: k for k, v in dictionary.items()}
