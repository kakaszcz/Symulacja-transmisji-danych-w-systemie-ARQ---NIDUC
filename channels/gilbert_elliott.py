import random


class GilbertElliott:
    def __init__(self, p_gb=0.005, p_bg=0.1, p_good=0.0001, p_bad=0.5):
        self.p_gb = p_gb
        self.p_bg = p_bg
        self.p_good = p_good
        self.p_bad = p_bad
        self.state = "GOOD"

    #dzieki call obiekt zachowuje sie jak funkcja
    def __call__(self, frame):
        received = bytearray(frame)

        for i in range(len(received)):
            for bit in range(8):
                #przejścia miedzy stanami
                if self.state == "GOOD":
                    if random.random() < self.p_gb:
                        self.state = "BAD"
                elif random.random() < self.p_bg:
                    self.state = "GOOD"

                #przekłamujemy bity
                ber = self.p_good if self.state == "GOOD" else self.p_bad
                if random.random() < ber:
                    mask = 1 << bit #pomocniczy bajt ktory w miejscu bitu ktory chcemy obrocic ma 1 a reszte 0
                    received[i] ^= mask #obracamy za pomoca XOR

        return bytes(received)