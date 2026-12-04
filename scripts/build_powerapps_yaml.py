# Generates the pasteable Power Apps YAML for the enquiry form (power-platform/power-apps/EnquiryForm.pa.yaml).
# Run: python scripts/build_powerapps_yaml.py
from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "power-platform" / "power-apps" / "EnquiryForm.pa.yaml"

LIST = "'Client Enquiries'"
CARD_W, CARD_Y, CARD_H = 680, 96, 652
PAD = 32
COL_W = (CARD_W - 2 * PAD - 24) // 2  # two columns with a 24px gap
LEFT = f"(Parent.Width - {CARD_W}) / 2 + {PAD}"
RIGHT = f"(Parent.Width - {CARD_W}) / 2 + {PAD + COL_W + 24}"
NAVY = "RGBA(31, 58, 95, 1)"
GREY = "RGBA(95, 99, 104, 1)"

SERVICES = ["AI automation", "AI chatbot or agent", "AI workshop or training", "Not sure yet"]
BUDGETS = ["Under £500", "£500 to £2,000", "£2,000 to £5,000", "Over £5,000", "Not sure"]

SUBMIT = f"""=If(
    IsBlank(Trim(txtName.Text)) || IsBlank(Trim(txtMessage.Text)) || !IsMatch(Trim(txtEmail.Text), Match.Email),
    Notify("Please add your name, a valid email address and a message.", NotificationType.Error),
    IfError(
        Patch(
            {LIST},
            Defaults({LIST}),
            {{
                Title: Trim(txtName.Text),
                Email: Lower(Trim(txtEmail.Text)),
                Company: Trim(txtCompany.Text),
                Phone: Trim(txtPhone.Text),
                ServiceInterest: ddService.Selected.Value,
                Budget: ddBudget.Selected.Value,
                Message: Trim(txtMessage.Text),
                Source: "Power Apps form"
            }}
        );
        Notify("Thanks, your enquiry has been sent. We will reply by email.", NotificationType.Success);
        Reset(txtName); Reset(txtEmail); Reset(txtCompany); Reset(txtPhone);
        Reset(ddService); Reset(ddBudget); Reset(txtMessage),
        Notify("Sorry, your enquiry could not be sent. Please try again.", NotificationType.Error)
    )
)"""


def label(name: str, text: str, x: str, y: int, w: int | str, h: int, size: int = 12, **props: str) -> dict:
    properties = {
        "Text": f'="{text}"',
        "X": f"={x}",
        "Y": f"={y}",
        "Width": f"={w}",
        "Height": f"={h}",
        "Size": f"={size}",
    }
    properties.update({k: f"={v}" for k, v in props.items()})
    return {name: {"Control": "Label", "Properties": properties}}


def text_input(name: str, hint: str, x: str, y: int, w: int, h: int = 40, multiline: bool = False) -> dict:
    properties = {
        "Default": '=""',
        "HintText": f'="{hint}"',
        "X": f"={x}",
        "Y": f"={y}",
        "Width": f"={w}",
        "Height": f"={h}",
        "Size": "=12",
    }
    if multiline:
        properties["Mode"] = "=TextMode.MultiLine"
    return {name: {"Control": "Classic/TextInput", "Properties": properties}}


def dropdown(name: str, items: list[str], default: str, x: str, y: int, w: int) -> dict:
    items_formula = "[" + ", ".join(f'"{item}"' for item in items) + "]"
    return {
        name: {
            "Control": "Classic/DropDown",
            "Properties": {
                "Items": f"={items_formula}",
                "Default": f'="{default}"',
                "X": f"={x}",
                "Y": f"={y}",
                "Width": f"={w}",
                "Height": "=40",
                "Size": "=12",
            },
        }
    }


def rectangle(name: str, x: str, y: int | str, w: int | str, h: int | str, fill: str, border: bool = False) -> dict:
    properties = {"X": f"={x}", "Y": f"={y}", "Width": f"={w}", "Height": f"={h}", "Fill": f"={fill}"}
    if border:
        properties.update({"BorderColor": "=RGBA(220, 223, 228, 1)", "BorderThickness": "=1"})
    return {name: {"Control": "Rectangle", "Properties": properties}}


def build_controls() -> list[dict]:
    row = {1: CARD_Y + 108, 2: CARD_Y + 184, 3: CARD_Y + 260, 4: CARD_Y + 336}
    full_w = CARD_W - 2 * PAD
    return [
        rectangle("rectBackground", "0", 0, "Parent.Width", "Parent.Height", "RGBA(244, 246, 250, 1)"),
        rectangle("rectHeader", "0", 0, "Parent.Width", 72, NAVY),
        label(
            "lblBrand",
            "Upward Forge",
            "24",
            18,
            300,
            36,
            20,
            Color="RGBA(255, 255, 255, 1)",
            FontWeight="FontWeight.Bold",
        ),
        rectangle(
            "rectCard", f"(Parent.Width - {CARD_W}) / 2", CARD_Y, CARD_W, CARD_H, "RGBA(255, 255, 255, 1)", border=True
        ),
        label(
            "lblTitle",
            "Tell us about your project",
            LEFT,
            CARD_Y + 20,
            full_w,
            36,
            20,
            Color=NAVY,
            FontWeight="FontWeight.Bold",
        ),
        label(
            "lblIntro",
            "Tell us what you would like AI to help with and we will get back to you by email.",
            LEFT,
            CARD_Y + 58,
            full_w,
            40,
            12,
            Color=GREY,
        ),
        label("lblName", "Full name *", LEFT, row[1], COL_W, 22),
        label("lblEmail", "Email *", RIGHT, row[1], COL_W, 22),
        text_input("txtName", "e.g. Sarah Jones", LEFT, row[1] + 24, COL_W),
        text_input("txtEmail", "you@business.co.uk", RIGHT, row[1] + 24, COL_W),
        label("lblCompany", "Business name", LEFT, row[2], COL_W, 22),
        label("lblPhone", "Phone", RIGHT, row[2], COL_W, 22),
        text_input("txtCompany", "Optional", LEFT, row[2] + 24, COL_W),
        text_input("txtPhone", "Optional", RIGHT, row[2] + 24, COL_W),
        label("lblService", "What do you need?", LEFT, row[3], COL_W, 22),
        label("lblBudget", "Rough budget", RIGHT, row[3], COL_W, 22),
        dropdown("ddService", SERVICES, "Not sure yet", LEFT, row[3] + 24, COL_W),
        dropdown("ddBudget", BUDGETS, "Not sure", RIGHT, row[3] + 24, COL_W),
        label("lblMessage", "Your message *", LEFT, row[4], full_w, 22),
        text_input(
            "txtMessage", "What would you like AI to help with?", LEFT, row[4] + 24, full_w, 150, multiline=True
        ),
        label(
            "lblPrivacy",
            "We only use these details to reply to your enquiry.",
            LEFT,
            row[4] + 184,
            full_w,
            24,
            10,
            Color=GREY,
        ),
        {
            "btnSubmit": {
                "Control": "Classic/Button",
                "Properties": {
                    "Text": '="Send enquiry"',
                    "OnSelect": SUBMIT,
                    "X": f"={LEFT}",
                    "Y": f"={row[4] + 220}",
                    "Width": "=200",
                    "Height": "=44",
                    "Size": "=13",
                    "Fill": f"={NAVY}",
                    "Color": "=RGBA(255, 255, 255, 1)",
                    "HoverFill": "=RGBA(43, 108, 176, 1)",
                    "FontWeight": "=FontWeight.Semibold",
                },
            }
        },
    ]


class _Dumper(yaml.SafeDumper):
    pass


def _str_presenter(dumper: yaml.SafeDumper, data: str) -> yaml.ScalarNode:
    style = "|" if "\n" in data else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", data, style=style)


_Dumper.add_representer(str, _str_presenter)


def main() -> None:
    header = (
        "# Paste into Power Apps Studio: select the screen in the Tree view, then Ctrl+V.\n"
        "# Generated by scripts/build_powerapps_yaml.py. Data source: the 'Client Enquiries' SharePoint list.\n"
    )
    body = yaml.dump(build_controls(), Dumper=_Dumper, sort_keys=False, allow_unicode=True, width=200, indent=2)
    OUT.write_text(header + body, encoding="utf-8")
    print(f"Wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
