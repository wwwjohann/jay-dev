import pygame
import pygame_gui
from scripts.screens.make_clan_screens.MakeClanScreenBase import MakeClanScreenBase
from scripts.screens.enums import GameScreen
import i18n

import random

from scripts.game_structure.game import Switch, switch_get_value
from scripts.ui.generate_box import get_box, BoxStyles

from scripts.game_structure.screen_settings import MANAGER
from scripts.ui.elements.image_button import UIImageButton
from scripts.ui.elements.checkbox import UICheckbox
from scripts.ui.elements.surface_image_button import UISurfaceImageButton
from scripts.ui.generate_button import ButtonStyles, get_button_dict
from scripts.ui.icon import Icon
from scripts.ui.scale import ui_scale, ui_scale_dimensions
from scripts.ui.theme import get_text_box_theme
from scripts.events_module.text_adjust import (
    event_text_adjust,
    shorten_text_to_fit
)
from scripts.cat.cats import Cat
from scripts.cat.enums import CatRank
from scripts.cat.pelts import Pelt
from scripts.cat.factories.new_cat_factory import NewCatFactory
from scripts.cat.sprites.load_sprites import sprites
from scripts.cat.constants import PERMANENT_CONDITIONS
from scripts.cat.personality import Personality
from scripts.cat.skills import SkillPath, Skill
from scripts.cat.conditions.gain_conditions import (
    gain_permanent_condition
)

TRAITS = list(Personality.trait_ranges["kit_traits"].keys())


class CustomCatScreen(MakeClanScreenBase):
    def __init__(self, name="custom_cat_screen"):
        super().__init__(name)
        # your edited cat
        self.custom_cat = None
        # the cat you started with
        self.starting_cat = None
        self.tortie = False

        # cat attributes that will be saved locally for now, then
        # actyally given to the cat when the cat is saved
        self.preview_age = "kitten"
        self.cat_condition = "None"

        self.current_page = 1
        self.current_option_page = 1
        self.current_category = None
        self.current_displayed_options = []

        self.MAX_OPTIONS = 9

        self.search_text = ""

        self.POSSIBLE_SKILLS = list(SkillPath)
        self.POSSIBLE_SKILLS.remove(SkillPath.TWOLEGCARE)
        self.POSSIBLE_SKILLS.remove(SkillPath.CHARMER)
        self.POSSIBLE_SKILLS.remove(SkillPath.SHOWCAT)
        self.POSSIBLE_SKILLS.remove(SkillPath.WANDERER)
        self.POSSIBLE_SKILLS.remove(SkillPath.SCAVENGER)
        self.POSSIBLE_SKILLS.remove(SkillPath.SURVIVOR)
        self.POSSIBLE_SKILLS.remove(SkillPath.BRAWLER)
        self.POSSIBLE_SKILLS.remove(SkillPath.INTIMIDATOR)
        self.POSSIBLE_SKILLS.remove(SkillPath.AMBUSHER)

        # BUTTONS

        # ALL buttons to be dynamically generated on every page
        # Dict{int: Dict{str: list[str]}}
        # tortie list
        tortie_pattern_list = []
        for pattern in Pelt.pelt_patterns.copy():
            if pattern in ("Tortie", "Calico", "TwoColour"):
                continue
            if pattern == "SingleColour":
                pattern = "single"
            pattern = pattern.lower()
            tortie_pattern_list.append(pattern)

        self.all_button_info: dict = {
            1: {
                "newborn_sprite": [0, 1, 2],
                "kitten_sprite": [0, 1, 2],
                "adolescent_sprite": [0, 1, 2],
                "adult_sprite": [0, 1, 2],
                "senior_sprite": [0, 1, 2],
                "gap": None,
                "fur_length": ["short", "medium", "long"],
                "reverse": [True, False]
            },
            2: {
                "pelt_colour": Pelt.all_pelt_colours,
                "pelt_name": Pelt.pelt_patterns.copy(),
                "white_patches": (
                    [None] +
                    Pelt.little_white +
                    Pelt.mid_white +
                    Pelt.high_white +
                    Pelt.mostly_white +
                    ["FULLWHITE"]
                ),
                "points": [None] + Pelt.point_markings,
                "vitiligo": [None] + Pelt.vitiligo_markings,
                "TORTIE_CHECKBOX": None,
                "tortie_marking": Pelt.tortie_patches,
                "tortie_colour": Pelt.all_pelt_colours,
                "tortie_pattern": tortie_pattern_list
            },
            3: {
                "tint": [None] + list(set(
                    list(sprites.cat_tints["tint_colours"].keys()) +
                    list(sprites.cat_tints["dilute_tint_colours"].keys()) +
                    list(sprites.cat_tints["remove_tone_tint_colours"].keys())
                )),
                "white_patches_tint": [None] + list(set(
                    list(sprites.white_patches_tints["tint_colours"].keys())
                )),
                "gap": None,
                "eye_colour": Pelt.all_eye_colours,
                "eye_colour2": [None] + Pelt.all_eye_colours,
                "gap2": None,
                "skin": Pelt.skin_sprites,
                "scar": [None] + Pelt.all_scars,
                "accessory": [None] + Pelt.all_lifegen_accessories
            },
            4: {
                "skill": ["Random"] + self.POSSIBLE_SKILLS,
                "trait": TRAITS,
                "gap3": None,
                "condition": ["None"] + [
                    cond for cond
                    in PERMANENT_CONDITIONS
                    if PERMANENT_CONDITIONS[cond]["can_be_congenital"]
                ],
                "gap4": None,
                "faith": ["flexible", "starclan", "dark forest", "neutral"]
            }
        }

        self.remove_invalid_entries()

        self.all_option_buttons = {}
        self.all_category_buttons = {}

        # other elements - containers, labels, etc
        self.page_elements = {}

    def remove_invalid_entries(self):
        """
        Removes invalid entries from the options dict
        Like Tortie, Calico, TwoColour, none tint
        """
        option_exclusions = {
            "pelt_name": ["TwoColour", "Tortie", "Calico"],
            "tint": ["none"],
            "white_patches_tint": ["none"]
        }
        for page_num, option_dict in self.all_button_info.items():
            for category in option_exclusions:
                if category in option_dict:
                    for option_to_remove in option_exclusions[category]:
                        option_dict[category].remove(option_to_remove)


    def screen_switches(self):
        super().screen_switches()
        self.starting_cat = Cat.all_cats.get(switch_get_value(Switch.cat))
        # dummy cat
        self.custom_cat = NewCatFactory.create_cat(rank=CatRank.KITTEN, moons=1)

        if self.starting_cat and not self.clan_info.your_cat:
            self.reset_custom_cat(copycat=self.starting_cat)
        elif self.clan_info.your_cat:
            self.custom_cat = self.clan_info.your_cat
        else:
            self.starting_cat = switch_get_value(Switch.possible_cats)[0]
            self.reset_custom_cat(copycat=self.starting_cat)

        self.elements["previous_step"].set_relative_position(
            ui_scale_dimensions((253, 630))
        )
        self.elements["next_step"].set_relative_position(ui_scale_dimensions((0, 630)))
        self.elements["next_step"].enable()

        self.elements["random_cat"] = UISurfaceImageButton(
            ui_scale(pygame.Rect((-65, 50), (130, 34))),
            Icon.DICE + " Random Cat",
            get_button_dict(ButtonStyles.PROFILE_LEFT, (130, 34)),
            object_id="@buttonstyles_profile_left",
            manager=MANAGER,
            anchors={"centerx": "centerx"},
        )
        self.elements["reset_cat"] = UISurfaceImageButton(
            ui_scale(pygame.Rect((65, 50), (130, 34))),
            "Reset Cat",
            get_button_dict(ButtonStyles.PROFILE_RIGHT, (130, 34)),
            object_id="@buttonstyles_profile_right",
            manager=MANAGER,
            anchors={"centerx": "centerx"},
        )

        self.elements["previous_page"] = UIImageButton(
            ui_scale(pygame.Rect((50, 526), (38, 50))),
            "",
            object_id="#arrow_right_fancy",
            starting_height=2,
            tool_tip_text="Return to the previous page"
        )
        self.elements["next_page"] = UIImageButton(
            ui_scale(pygame.Rect((180, 526), (38, 50))),
            "",
            object_id="#arrow_left_fancy",
            starting_height=2,
            tool_tip_text="Go to the next page"
        )

        self.elements["categories_frame"] = pygame_gui.elements.UIImage(
            ui_scale(pygame.Rect((30, 100), (208, 500))),
            get_box(BoxStyles.FRAME, (208, 500)),
            manager=MANAGER
        )
        self.elements["options_frame"] = pygame_gui.elements.UIImage(
            ui_scale(pygame.Rect((560, 100), (208, 500))),
            get_box(BoxStyles.FRAME, (208, 500)),
            manager=MANAGER
        )
        self.create_controls()

        self.load_page()

    def handle_event(self, event):
        if event.type == pygame_gui.UI_BUTTON_START_PRESS:
            if event.ui_element == self.elements["previous_step"]:
                self.change_screen(GameScreen.MAKE_CLAN_CHOOSE_CATS)
            elif event.ui_element == self.elements["next_step"]:
                self._assign_cat()
                self.change_screen(GameScreen.MAKE_CLAN_YOUR_NAME)
            elif event.ui_element == self.elements["random_cat"]:
                self.cat_condition = "None"
                self.custom_cat = NewCatFactory.create_cat(rank=CatRank.KITTEN, moons=1)
                if self.custom_cat.pelt.tortie_base:
                    self.tortie = True
                    if "TORTIE_CHECKBOX" in self.page_elements:
                        self.page_elements["TORTIE_CHECKBOX"].check()
                else:
                    self.tortie = False
                    if "TORTIE_CHECKBOX" in self.page_elements:
                        self.page_elements["TORTIE_CHECKBOX"].uncheck()
                    
                self.update_page()
            elif event.ui_element == self.elements["reset_cat"]:
                self.reset_custom_cat()
                self.update_page()
            elif event.ui_element == self.elements["previous_page"]:
                self.current_page -= 1
                self.current_category = None
                self.load_page()
            elif event.ui_element == self.elements["next_page"]:
                self.current_page += 1
                self.current_category = None
                self.load_page()
            elif "TORTIE_CHECKBOX" in self.page_elements and event.ui_element == self.page_elements["TORTIE_CHECKBOX"]:
                if self.tortie:
                    self.tortie = False
                    self.page_elements["TORTIE_CHECKBOX"].uncheck()
                    self.set_tortie()
                else:
                    self.tortie = True
                    self.page_elements["TORTIE_CHECKBOX"].check()
                    self.set_tortie()
                self.update_page()
            elif event.ui_element == self.elements["cycle_back"]:
                # get the available options
                options_list = self.current_options()
                # get the current value, then the index of it within the options list
                current_value = self.get_cat_pelt_value(self.current_category)

                current_index = options_list.index(current_value)
                # we're cycling backward, so -1 from the index.
                # circle back around to the end of the list if we're at the start
                next_index = current_index - 1
                if next_index <= -1:
                    next_index = len(options_list) - 1
                next_value = options_list[next_index]

                if self.current_option_page != self.get_page_num_of_value(next_value):
                    self.current_option_page = self.get_page_num_of_value(next_value)

                self.assign_new_cat_value(next_value)
                self.update_page()
            elif event.ui_element == self.elements["cycle_forward"]:
                options_list = self.current_options()
                current_value = self.get_cat_pelt_value(self.current_category)

                current_index = options_list.index(current_value)
                next_index = current_index + 1
                if next_index >= len(options_list):
                    next_index = 0
                next_value = options_list[next_index]

                if self.current_option_page != self.get_page_num_of_value(next_value):
                    self.current_option_page = self.get_page_num_of_value(next_value)

                self.assign_new_cat_value(next_value)
                self.update_page()
            elif event.ui_element == self.page_elements["next_page"]:
                self.current_option_page += 1
                self.generate_option_buttons()
            elif event.ui_element == self.page_elements["previous_page"]:
                self.current_option_page -= 1
                self.generate_option_buttons()
            elif event.ui_element == self.elements["random_option"]:
                options_list = self.current_options()
                next_value = random.choice(options_list)

                if self.current_option_page != self.get_page_num_of_value(next_value):
                    self.current_option_page = self.get_page_num_of_value(next_value)
                self.assign_new_cat_value(next_value)
                self.update_page()
            for key, button in self.all_category_buttons.items():
                if event.ui_element == button:
                    self.current_category = key
                    current_value = self.get_cat_pelt_value(self.current_category)
                    self.current_option_page = self.get_page_num_of_value(current_value)
                    self.load_page()
            for key, button in self.all_option_buttons.items():
                if event.ui_element == button:
                    self.assign_new_cat_value(key)
                    self.update_page()

        return super().handle_event(event)

    def _assign_cat(self):
        self.preview_age = "kitten"
        if self.cat_condition:
            gain_permanent_condition(self.custom_cat, self.cat_condition)
        self.update_sprite()
        self.clan_info.your_cat = self.custom_cat
    
    def correct_conditions_and_scars(self):
        # give scars to conditions
        if self.cat_condition == "born_without_tail":
            self.assign_new_cat_value("NOTAIL", "scar")
        elif self.cat_condition == "born_without_leg":
            self.assign_new_cat_value("NOPAW", "scar")
        if self.cat_condition == "paralyzed":
            self.custom_cat.pelt.paralyzed = True
        else:
            self.custom_cat.pelt.paralyzed = False

        # and take scars away if condition is wrong
        if "NOTAIL" in self.custom_cat.pelt.scars and self.cat_condition != "born_without_tail":
            self.assign_new_cat_value(None, "scar")
        elif "NOPAW" in self.custom_cat.pelt.scars and self.cat_condition != "born_without_leg":
            self.assign_new_cat_value(None, "scar")

        self.custom_cat.pelt.rebuild_sprite = True

    # SPRITE UPDATING
    def update_sprite(self):
        preview_age_dict = {
            "newborn": 0,
            "kitten": 1,
            "adolescent": 6,
            "adult": 12,
            "senior": 120
        }
        self.custom_cat.moons = preview_age_dict[self.preview_age]

        self.custom_cat.pelt.rebuild_sprite = True

        if "your_cat_image" in self.elements:
            self.elements["your_cat_image"].kill()
        self.elements["your_cat_image"] = pygame_gui.elements.UIImage(
            ui_scale(pygame.Rect((0, -50), (160, 160))),
            pygame.transform.scale(
                self.custom_cat.sprite, ui_scale_dimensions((160, 160))
            ),
            starting_height=1,
            manager=MANAGER,
            anchors={"centerx": "centerx", "centery": "centery"},
        )

    def reset_custom_cat(self, copycat=None):
        self.custom_cat.moons = 1
        self.custom_cat.pelt.name = copycat.pelt.name if copycat else "SingleColour"
        self.custom_cat.pelt.colour = copycat.pelt.colour if copycat else "WHITE"
        self.custom_cat.pelt.accessory = copycat.pelt.accessory if copycat else tuple()
        self.custom_cat.pelt.inventory = copycat.pelt.inventory if copycat else []
        self.custom_cat.pelt.white_patches = (
            copycat.pelt.white_patches if copycat else None
        )
        self.custom_cat.pelt.points = (
            copycat.pelt.points if copycat else None
        )
        self.custom_cat.pelt.vitiligo = (
            copycat.pelt.vitiligo if copycat else None
        )
        self.custom_cat.pelt.tortie_base = copycat.pelt.tortie_base if copycat else None
        self.custom_cat.pelt.tortie_colour = (
            copycat.pelt.tortie_colour if copycat else None
        )
        self.custom_cat.pelt.tortie_marking = (
            copycat.pelt.tortie_marking if copycat else None
        )
        self.custom_cat.pelt.tortie_pattern = (
            copycat.pelt.tortie_pattern if copycat else None
        )
        self.custom_cat.pelt.tortie_patches = (
            copycat.pelt.tortie_patches if copycat else None
        )
        self.custom_cat.pelt.tint = copycat.pelt.tint if copycat else None
        self.custom_cat.pelt.white_patches_tint = (
            copycat.pelt.white_patches_tint if copycat else None
        )
        self.custom_cat.pelt.eye_colour = copycat.pelt.eye_colour if copycat else "BLUE"
        self.custom_cat.pelt.eye_colour2 = copycat.pelt.eye_colour2 if copycat else None
        self.custom_cat.pelt.length = copycat.pelt.length if copycat else "short"

        self.custom_cat.pelt.skin = copycat.pelt.skin if copycat else "PINK"
        self.custom_cat.pelt.reverse = copycat.pelt.reverse if copycat else False

        pelt_length = self.custom_cat.pelt.length
        if pelt_length == "medium":
            pelt_length = "short"
        self.custom_cat.pelt.cat_sprites = (
            copycat.pelt.cat_sprites
            if copycat
            else {
                "newborn": "newborn0",
                "kitten": "kitten0",
                "adolescent": f"adolescent_{pelt_length}0",
                "adult": f"adult_{pelt_length}0",
                "para_adult": f"para_adult_{pelt_length}0",
                "senior": "senior0",
            }
        )
        self.custom_cat.pelt.cat_sprites[
            "young adult"
        ] = self.custom_cat.pelt.cat_sprites["adult"]
        self.custom_cat.pelt.cat_sprites[
            "senior adult"
        ] = self.custom_cat.pelt.cat_sprites["adult"]

        # tortie variable for button func
        if self.custom_cat.pelt.tortie_base:
            self.tortie = True
        else:
            self.tortie = False
        #  --

    def update_page(self):
        """
        Updates page buttons + sprite without rebuilding.
        Use when options are selected on the right side.
        """
        self.set_preview_age()
        self.correct_conditions_and_scars()
        self.update_sprite()
        self.generate_option_buttons()

    def load_page(self):
        """
        Rebuilds the current page.
        Use when category or page is changed.
        """
        self.open_page()
        self.update_page()

    def set_preview_age(self):
        if "_sprite" in self.current_category:
            self.preview_age = self.current_category.split("_")[0]

    # PAGES ---------------------------->
    def open_page(self):
        """
        PAGES OF THE CUSTOMISER
        """
        for ele in self.all_option_buttons:
            self.all_option_buttons[ele].kill()
        self.all_option_buttons = {}

        for ele in self.all_category_buttons:
            self.all_category_buttons[ele].kill()
        self.all_category_buttons = {}

        for ele in self.page_elements:
            self.page_elements[ele].kill()
        self.page_elements = {}

        if self.current_page == 1:
            # page 1 has a unique layout
            pass
        # create category buttons
        y_pos = 120
        x_pos = 50

        # first create ALL category buttons
        category_name_override = {
            "pelt_name": "pattern",
            "white_patches_tint": "patches tint",
            "eye_colour2": "heterochromia"
        }
        for category in self.all_button_info[self.current_page]:
            if "gap" in category:
                y_pos += 45
                continue
            if category == "TORTIE_CHECKBOX":
                self.page_elements[category] = UICheckbox(
                    position=(x_pos + 50, y_pos),
                    check=self.tortie,
                    manager=MANAGER,
                )
                self.page_elements[category + "_LABEL"] = pygame_gui.elements.UITextBox(
                    "Tortie",
                    ui_scale(pygame.Rect((x_pos + 78, y_pos + 3), (100, 30))),
                    object_id=get_text_box_theme("#text_box_26_horizleft"),
                    manager=MANAGER,
                )
                y_pos += 45
                continue
            # set category to the first option on page load
            if not self.current_category:
                if self.preview_age and self.current_page == 1:
                    self.current_category = f"{self.preview_age}_sprite"
                else:
                    self.current_category = category
                    current_value = self.get_cat_pelt_value(self.current_category)
                    self.current_option_page = self.get_page_num_of_value(current_value)
            # --
            category_display = (
                                category.replace("_", " ")
                                if category not in category_name_override
                                else category_name_override[category]
                            )
            new_category_display = shorten_text_to_fit(category_display, 150)
            self.all_category_buttons[category] = UISurfaceImageButton(
                ui_scale(pygame.Rect((x_pos, y_pos), (170, 34))),
                event_text_adjust(Cat, new_category_display),
                get_button_dict(ButtonStyles.ROUNDED_RECT, (170, 34)),
                object_id="@buttonstyles_rounded_rect",
                manager=MANAGER,
                tool_tip_text=category_display
            )
            y_pos += 45

        if "options_container" in self.page_elements:
            self.page_elements["options_container"].kill()
        self.page_elements["options_container"] = pygame_gui.core.UIContainer(
            ui_scale(pygame.Rect((580, 120), (200, 400))),
            starting_height=3,
            manager=MANAGER,
        )
        self.page_elements["previous_page"] = UIImageButton(
            ui_scale(pygame.Rect((580, 526), (38, 50))),
            "",
            object_id="#arrow_right_fancy",
            starting_height=2,
        )
        self.page_elements["next_page"] = UIImageButton(
            ui_scale(pygame.Rect((710, 526), (38, 50))),
            "",
            object_id="#arrow_left_fancy",
            starting_height=2,
        )
        # now the options for the current category
        self.generate_option_buttons()

    def create_descriptor(self):
        if "descriptor" in self.page_elements:
            self.page_elements["descriptor"].kill()
        
        if self.current_page == 1:
            return

        value = self.get_option_name(self.get_cat_pelt_value(self.current_category))
        string = value
        if self.current_category == "pelt_colour":
            string = f"You have <b>{value.lower()}</b> fur."
        elif self.current_category == "pelt_name":
            string = f"You have a <b>{value.lower()}</b> pelt."
        elif self.current_category == "white_patches":
            value = value.upper()
            if value in Pelt.little_white:
                string = "You have <b>low</b> white spotting."
            elif value in Pelt.mid_white:
                string = "You have <b>mid</b> white spotting."
            elif value in Pelt.high_white + Pelt.mostly_white:
                string = "You have <b>high</b> white spotting."
            else:
                string = "You have no white spotting."
        elif self.current_category == "trait":
            string = f"You will be <b>{value.lower()}</b>."
        elif self.current_category == "skill":
            if value in ("clever", "intimidating", "surviving", "efficient"):
                string = f"You will be very <b>{value}</b>."
            elif value == "dark forest":
                string = "You will have an interest in the <b>Dark Forest</b>."
            elif value == "starclan":
                string = "You will have an interest in <b>StarClan</b>."
            elif value == "omen":
                string = "You will have an interest in <b>omens</b>."
            elif value == "grace":
                string = "You will be very <b>graceful</b>."
            else:
                string = f"You will have an interest in <b>{value}</b>."
        elif self.current_category == "condition":
            condition_string_dict = {
                "None": "no conditions",
                "weak leg": "with <b>a weak leg</b>",
                "born without a tail": "<b>without a tail</b>",
                "raspy lungs": "with <b>raspy lungs</b>",
                "partial hearing loss": "with <b>partial hearing loss</b>",
                "constant joint pain": "with <b>constant joint pain</b>",
                "allergies": "with <b>allergies</b>",
                "selective mutism": "with <b>selective mutism</b>",
                "crooked jaw": "with a <b>crooked jaw</b>",
                "born without a leg": "with <b>a missing leg</b>",
                "twisted leg": "with a <b>twisted leg</b>",
                "wasting disease": "with a <b>wasting disease</b>",
                "strange lump": "with a <b>strange lump</b>",
                "blind": "<b>blind</b>",
                "one bad eye": "with <b>one bad eye</b>",
                "failing eyesight": "with <b>failing eyesight</b>",
                "deaf": "<b>deaf</b>",
                "seizure prone": "prone to <b>seizures</b>",
                "persistent headaches": "with <b>persistent headaches</b>",
                "persistent exhaustion": "with <b>persistent exhaustion</b>",
                "weakened muscles": "with <b>weakened muscles</b>",
                "paralyzed": "<b>paralyzed</b>",
                "absent": "with an <b>absent mind</b>"
            }
            string = f"You will be born {condition_string_dict[value]}."

        self.page_elements["descriptor"] = pygame_gui.elements.UITextBox(
                string,
                ui_scale(pygame.Rect((0, 450), (300, 30))),
                object_id=get_text_box_theme("#text_box_26_horizcenter"),
                manager=MANAGER,
                anchors={"centerx": "centerx"}
            )

    def generate_option_buttons(self):
        """
        Creates all option buttons for the right-side column.
        """

        for ele in self.all_option_buttons:
            self.all_option_buttons[ele].kill()
        self.all_option_buttons = {}

        self.current_displayed_options = []
        y_pos = 0
        x_pos = 0

        item_count_start = (self.current_option_page - 1) * self.MAX_OPTIONS
        displayed_item_count = 0

        all_options_list = self.current_options()

        # this indexerror means we're at the end and need to loop back around
        try:
            starting_item = all_options_list[item_count_start]
        except IndexError:
            starting_item = all_options_list[0]

        count_started = False

        duped_acc_names = {}

        self.create_descriptor()

        for option in all_options_list:
            if option == starting_item:
                count_started = True
            if not count_started:
                continue

            if self.current_category == "accessory" and option:
                option_display = i18n.t(f"cat.accessories.{option}", count=0)

                potential_collar = "".join(
                    [x for x in option if not x.islower() and not x.isdigit()]
                ).strip("_")
                for style in Pelt.collar_styles:
                    if style == potential_collar:
                        if potential_collar not in duped_acc_names:
                            duped_acc_names[potential_collar] = 1
                        else:
                            duped_acc_names[potential_collar] += 1
                        option_display = (
                            i18n.t(f"cat.accessories.{potential_collar}", count=0)
                        )
                        if duped_acc_names[potential_collar] > 1:
                            option_display += f" ({duped_acc_names[potential_collar]})"
                        break
            else:
                option_display = self.get_option_name(option)

            new_option_display = shorten_text_to_fit(option_display.capitalize(), 150)

            self.current_displayed_options.append(option)
            self.all_option_buttons[option] = UISurfaceImageButton(
                ui_scale(pygame.Rect((x_pos - 15, y_pos), (170, 34))),
                event_text_adjust(Cat, new_option_display),
                get_button_dict(ButtonStyles.ROUNDED_RECT, (170, 34)),
                object_id="@buttonstyles_rounded_rect",
                manager=MANAGER,
                container=self.page_elements["options_container"],
                anchors={"centerx": "centerx"},
                tool_tip_text=option_display
            )
            y_pos += 45
            displayed_item_count += 1
            if displayed_item_count >= self.MAX_OPTIONS:
                break

        self.update_buttons()

    def get_option_name(self, option):
        option_name_override = {
            # pelt colours
            "PALEGREY": "Pale grey",
            "DARKGREY": "Dark grey",
            "PALEGINGER": "Pale ginger",
            "DARKGINGER": "Dark ginger",
            "LIGHTBROWN": "Light brown",
            "DARKBROWN": "Dark brown",

            # eye colours
            "PALEGREEN": "Pale green",
            "DARKBLUE": "Dark blue",
            "HEATHERBLUE": "Heather blue",
            "PALEBLUE": "Pale blue",
            "PALEYELLOW": "Pale Yellow",
            "GREENYELLOW": "Green-yellow",
            "GRASSYGREEN": "Grassy green",

            # skin
            "LIGHTMARBLED": "Light marbled",
            "DARKMARBLED": "Dark marbled",
            "LIGHTBLUE": "Light blue",

            # scars
            "MANLEG": "Mangled leg",
            "MANTAIL": "Mangled tail",
            "RIGHTBLIND": "Right eye",
            "LEFTBLIND": "Left eye",
            "BOTHBLIND": "Both eyes",
            "BURNPAWS": "Burnt paws",
            "BURNTAIL": "Burnt tail",
            "BURNBELLY": "Burnt belly",
            "BEAKCHEEK": "Beak bite (cheek)",
            "BEAKLOWER": "Beak bite (shoulder)",
            "BURNRUMP": "Burnt rump",
            "CATBITE": "Cat bite",
            "RATBITE": "Rat bite",
            "FROSTFACE": "Frostbite (face)",
            "FROSTTAIL": "Frostbite (tail)",
            "FROSTMITT": "Frostbite (front paw)",
            "FROSTSOCK": "Frostbite (back paw)",
            "QUILLCHUNK": "Quilled leg",
            "QUILLSCRATCH": "Quilled cheek",
            "TAILSCAR": "Tail",
            "TAILBASE": "Tail base",
            "TOETRAP": "Wrist",
            "SNAKE": "Snake bite",
            "LEGBITE": "Leg bite",
            "NECKBITE": "Neck bite",
            "HINDLEG": "Hind leg",
            "QUILLSIDE": "Quilled flank",
            "SCRATCHSIDE": "Side scratch",
            "BEAKSIDE": "Beak bite (flank)",
            "CATBITETWO": "Cat bite (2)",
            "SNAKETWO": "Snake bite (2)",
            "LEFTEAR": "Left ear",
            "RIGHTEAR": "Right ear",
            "NOTAIL": "No tail",
            "NOLEFTEAR": "No left ear",
            "NORIGHTEAR": "No right ear",
            "NOEAR": "No ears",
            "HALFTAIL": "Half tail",
            "NOPAW": "No leg",

            # vit
            "VITILIGOTWO": "Vitiligo (2)"
        }
        option_display = (
                str(option).capitalize()
                if option not in option_name_override
                else option_name_override[option]
            )
        if self.current_category == "condition" and option != "None":
            option_display = i18n.t(f"conditions.permanent_conditions.{option}")
        elif self.current_category == "skill" and option != "Random":
            option_display = Skill(option, points=0).get_short_skill_string()

        return option_display

    def get_page_num_of_value(self, value):
        """
        Takes a value and returns the option page number
        that value is a part of.
        """
        all_options = self.all_button_info[self.current_page][self.current_category]

        item_count = 0
        page_count = 1
        for option in all_options:
            if option == value:
                break
            item_count += 1
            if item_count == self.MAX_OPTIONS:
                page_count += 1
                item_count = 0

        return page_count
    # --------------------------------->

    def current_options(self):
        options_list = self.all_button_info[self.current_page][self.current_category]

        new_options_list = []
        if self.search_text:
            for opt in options_list:
                if self.search_text.lower() in str(opt).lower():
                    new_options_list.append(opt)
            if new_options_list:
                return new_options_list

        return options_list

    def create_controls(self):
        """
        sprite controls like cycle and per-option randomise
        """
        self.elements["cycle_back"] = UISurfaceImageButton(
            ui_scale(pygame.Rect((340, 400), (34, 34))),
            Icon.ARROW_LEFT,
            get_button_dict(ButtonStyles.ICON, (34, 34)),
            object_id="@buttonstyles_icon",
            manager=MANAGER,
        )
        self.elements["random_option"] = UISurfaceImageButton(
            ui_scale(pygame.Rect((380, 400), (34, 34))),
            Icon.DICE,
            get_button_dict(ButtonStyles.ICON, (34, 34)),
            object_id="@buttonstyles_icon",
            manager=MANAGER,
        )
        self.elements["cycle_forward"] = UISurfaceImageButton(
            ui_scale(pygame.Rect((420, 400), (34, 34))),
            Icon.ARROW_RIGHT,
            get_button_dict(ButtonStyles.ICON, (34, 34)),
            object_id="@buttonstyles_icon",
            manager=MANAGER,
        )

    def update_buttons(self):
        if self.current_page >= len(list(self.all_button_info.keys())):
            self.elements["next_page"].disable()
        else:
            self.elements["next_page"].enable()
        if self.current_page <= 1:
            self.elements["previous_page"].disable()
        else:
            self.elements["previous_page"].enable()

        for key, button in self.all_category_buttons.items():
            if self.current_category == key:
                button.disable()
            else:
                button.enable()

        for key, button in self.all_option_buttons.items():
            if key == self.get_cat_pelt_value(self.current_category):
                button.disable()
            else:
                button.enable()

        # tortie buttons
        if self.current_page == 2:
            if self.tortie:
                self.all_category_buttons["tortie_marking"].enable()
                self.all_category_buttons["tortie_colour"].enable()
                self.all_category_buttons["tortie_pattern"].enable()
                self.all_category_buttons[self.current_category].disable()
            else:
                self.all_category_buttons["tortie_marking"].disable()
                self.all_category_buttons["tortie_colour"].disable()
                self.all_category_buttons["tortie_pattern"].disable()

        options_list = self.current_options()

        starting_index = (self.current_option_page - 1) * self.MAX_OPTIONS
        remaining_options = 0
        for option in options_list[starting_index:]:
            remaining_options += 1

        if remaining_options <= self.MAX_OPTIONS:
            self.page_elements["next_page"].disable()
        else:
            self.page_elements["next_page"].enable()

        if options_list[0] in self.current_displayed_options:
            self.page_elements["previous_page"].disable()
        else:
            self.page_elements["previous_page"].enable()

    def get_cat_pelt_value(self, key):
        """
        takes a key (pelt_colour, pelt_name, etc) and returns that value on the custom cat
        """
        pelt_name = self.custom_cat.pelt.name if not self.tortie else self.custom_cat.pelt.tortie_base
        if pelt_name == "TwoColour":
            pelt_name = "SingleColour"
        value_dict = {
            "newborn_sprite": int(self.custom_cat.pelt.cat_sprites["newborn"][-1]),
            "kitten_sprite": int(self.custom_cat.pelt.cat_sprites["kitten"][-1]),
            "adolescent_sprite": int(self.custom_cat.pelt.cat_sprites["adolescent"][-1]),
            "adult_sprite": int(self.custom_cat.pelt.cat_sprites["adult"][-1]),
            "senior_sprite": int(self.custom_cat.pelt.cat_sprites["senior"][-1]),
            "fur_length": self.custom_cat.pelt.length,
            "reverse": self.custom_cat.pelt.reverse,
            "preview_age": self.preview_age,
            "pelt_colour": self.custom_cat.pelt.colour,
            "pelt_name": self.custom_cat.pelt.name if not self.tortie else self.custom_cat.pelt.tortie_base.capitalize(),
            "tint": self.custom_cat.pelt.tint,
            "white_patches": self.custom_cat.pelt.white_patches,
            "white_patches_tint": self.custom_cat.pelt.white_patches_tint,
            "points": self.custom_cat.pelt.points,
            "vitiligo": self.custom_cat.pelt.vitiligo,
            "tortie_marking": self.custom_cat.pelt.tortie_marking,
            "tortie_pattern": self.custom_cat.pelt.tortie_pattern,
            "tortie_colour": self.custom_cat.pelt.tortie_colour,
            "eye_colour": self.custom_cat.pelt.eye_colour,
            "eye_colour2": self.custom_cat.pelt.eye_colour2,
            "skin": self.custom_cat.pelt.skin,
            "scar": self.custom_cat.pelt.scars[0] if self.custom_cat.pelt.scars else None,
            "accessory": self.custom_cat.pelt.accessory[0] if self.custom_cat.pelt.accessory else None,
            "skill": self.custom_cat.skills.primary.path,
            "trait": self.custom_cat.personality.trait,
            "condition": self.cat_condition,
            "faith": self.custom_cat.lock_faith
        }
        new_value = value_dict[key]
        if key == "pelt_name":
            # manual corrections
            if new_value in ("Singlecolour", "singlecolour", "Single", "TwoColour", "Twocolour"):
                new_value = "SingleColour"
        return new_value

    def get_sprite_string(self, age, value):
        pelt_length = self.custom_cat.pelt.length
        if pelt_length == "medium":
            pelt_length = "short"
        sprite_dict = {
            "newborn": f"newborn{value}",
            "kitten": f"kitten{value}",
            "adolescent": f"adolescent_{pelt_length}{value}",
            "adult": f"adult_{pelt_length}{value}",
            "senior": f"senior{value}"
        }

        return sprite_dict[age]

    def assign_new_cat_value(self, value, category=None):
        """
        updates the sprite with new info.
        :param value: what the current category will be set as. e.g. SILVER, long, 0, AURORA
        """

        pelt_length = self.custom_cat.pelt.length
        if pelt_length == "medium":
            pelt_length = "short"
        
        if not category:
            category = self.current_category

        # PAGE 1 -------------------------------->
        if category == "newborn_sprite":
            self.custom_cat.pelt.cat_sprites["newborn"] = self.get_sprite_string("newborn", value)
        elif category == "kitten_sprite":
            self.custom_cat.pelt.cat_sprites["kitten"] = self.get_sprite_string("kitten", value)
        elif category == "adolescent_sprite":
            self.custom_cat.pelt.cat_sprites["adolescent"] = self.get_sprite_string("adolescent", value)
        elif category == "adult_sprite":
            self.custom_cat.pelt.cat_sprites["adult"] = self.get_sprite_string("adult", value)
            self.custom_cat.pelt.cat_sprites["young adult"] = self.get_sprite_string("adult", value)
            self.custom_cat.pelt.cat_sprites["senior adult"] = self.get_sprite_string("adult", value)
        elif category == "senior_sprite":
            self.custom_cat.pelt.cat_sprites["senior"] =self.get_sprite_string("senior", value)

        elif category == "fur_length":
            self.custom_cat.pelt.length = value
            self.custom_cat.pelt.cat_sprites["adolescent"] = self.get_sprite_string("adolescent", 0)
            self.custom_cat.pelt.cat_sprites["young adult"] = self.get_sprite_string("adult", 0)
            self.custom_cat.pelt.cat_sprites["adult"] = self.get_sprite_string("adult", 0)
            self.custom_cat.pelt.cat_sprites["senior adult"] = self.get_sprite_string("adult", 0)
            self.custom_cat.pelt.cat_sprites["para_adult"] = f"para_adult_{pelt_length}0"
        elif category == "reverse":
            self.custom_cat.pelt.reverse = value

        elif category == "preview_age":
            self.preview_age = value

        # PAGE 2 -------------------------------->
        if category == "pelt_colour":
            self.custom_cat.pelt.colour = value
        elif category == "pelt_name":
            if self.tortie:
                if value == "SingleColour":
                    value = "single"
                self.custom_cat.pelt.tortie_base = value.lower()
                self.custom_cat.pelt.name = "Tortie"
            else:
                if value in ("Singlecolour", "single", "TwoColour", "singlecolour"):
                    value = "SingleColour"
                self.custom_cat.pelt.name = value
        elif category == "white_patches":
            self.custom_cat.pelt.white_patches = value
        elif category == "points":
            self.custom_cat.pelt.points = value
        elif category == "vitiligo":
            self.custom_cat.pelt.vitiligo = value

        elif category == "tortie_marking":
            self.custom_cat.pelt.tortie_marking = value
        elif category == "tortie_colour":
            self.custom_cat.pelt.tortie_colour = value
        elif category == "tortie_pattern":
            if value in ("SingleColour", "Singlecolour", "TwoColour", "Twocolour"):
                value = "single"
            self.custom_cat.pelt.tortie_pattern = value.lower()

        # PAGE 3 -------------------------------->
        elif category == "tint":
            self.custom_cat.pelt.tint = value
        elif category == "white_patches_tint":
            self.custom_cat.pelt.white_patches_tint = value
        elif category == "eye_colour":
            self.custom_cat.pelt.eye_colour = value
        elif category == "eye_colour2":
            self.custom_cat.pelt.eye_colour2 = value
        elif category == "skin":
            self.custom_cat.pelt.skin = value
        elif category == "scar":
            if value is None:
                self.custom_cat.pelt.scars = tuple()
            else:
                self.custom_cat.pelt.scars = tuple(value for value in [value])
        elif category == "accessory":
            if value is None:
                self.custom_cat.pelt.accessory = tuple()
            else:
                self.custom_cat.pelt.accessory = tuple(value for value in [value])
        elif category == "skill":
            if value == "Random":
                self.custom_cat.skills.primary = Skill(random.choice(self.POSSIBLE_SKILLS), points=0)
            else:
                self.custom_cat.skills.primary = Skill(value, points=0)
        elif category == "trait":
            self.custom_cat.personality.trait = value
        elif category == "condition":
            self.cat_condition = value
        elif category == "faith":
            self.custom_cat.lock_faith = value

    def set_tortie(self):
        """
        Resets cat pelt params when tortie box is checked or unchecked
        """
        if self.tortie:
            self.custom_cat.pelt.tortie_base = self.custom_cat.pelt.name
            self.custom_cat.pelt.name = "Tortie"
            self.custom_cat.pelt.tortie_marking = "ONE"
            self.custom_cat.pelt.tortie_pattern = "single"
            self.custom_cat.pelt.tortie_colour = "GINGER"
        else:
            self.custom_cat.pelt.name = self.custom_cat.pelt.tortie_base
            self.custom_cat.pelt.tortie_base = None
            self.custom_cat.pelt.tortie_marking = None
            self.custom_cat.pelt.tortie_pattern = None
            self.custom_cat.pelt.tortie_colour =None

    def exit_screen(self):
        self.current_category = None
        self.current_page = 1
        self.preview_age = "kitten"

        for ele in self.all_option_buttons:
            self.all_option_buttons[ele].kill()
        self.all_option_buttons = {}

        for ele in self.all_category_buttons:
            self.all_category_buttons[ele].kill()
        self.all_category_buttons = {}

        for ele in self.elements:
            self.elements[ele].kill()
        self.elements = {}

        for ele in self.page_elements:
            self.page_elements[ele].kill()
        self.page_elements = {}

        super().exit_screen()
