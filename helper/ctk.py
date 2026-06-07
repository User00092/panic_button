from customtkinter import CTkProgressBar, CTkFrame, IntVar, CTkScrollableFrame
from typing import Any, Optional, Union, Tuple

def CTkWindowSeparator(
    master: CTkFrame | CTkScrollableFrame,
    size: int = 2, #1 doesn't work becuase CustomTkinter has an inbuilt function that rounds width and height to the nearest even number
    length: int = 75, #It is 75 percent. 75% * window width = Length of Separator
    orientation: str = "Horizontal",
    colour: Optional[Union[str, Tuple[str, str]]] = None
):
    print(master.winfo_width())
    SetColour = colour
    var = IntVar()
    var.set(100)
    if orientation == "Horizontal":
        LineLength = int(length/100 * master.winfo_width())
        Separator = CTkProgressBar(master=master, height=size, width=LineLength, variable=var)
    else:
        LineLength = int(length/100 * master.winfo_height())
        Separator = CTkProgressBar(master=master, width=size, height=LineLength, variable=var)

    if SetColour:
        Separator.configure(progress_color=SetColour, fg_color=SetColour)
    return Separator
  