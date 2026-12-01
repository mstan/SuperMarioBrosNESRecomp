#include "cyc_widescreen.h"
#include "mod_runtime.h"
#include "game_widescreen.h"

#include <stdio.h>

static void reset_widescreen(void) {
    game_widescreen_set_mod_enabled(0);
}

static void activate_widescreen(void) {
    const char *package = "nesrecomp.widescreen";
    char aspect[32] = "fit", hud[32] = "edges", enemies[32]="viewport";
    nes_mod_option_value(package, "widescreen", "aspect", aspect, sizeof aspect);
    nes_mod_option_value(package, "widescreen", "hud", hud, sizeof hud);
    nes_mod_option_value(package,"widescreen","enemy_activation",enemies,sizeof enemies);
    game_widescreen_configure(aspect, hud, enemies);
    char camera[32] = "edges";
    nes_mod_option_value(package, "widescreen", "camera", camera, sizeof camera);
    game_widescreen_set_camera(camera);
    game_widescreen_set_mod_enabled(1);
}

/* The engine owns the Widescreen mod (cyc_widescreen.h); this is the hook. */
static void apply_widescreen(void *ctx, bool on, const char *aspect) {
    (void)ctx; (void)aspect;
    if (on) activate_widescreen(); else reset_widescreen();
}
static const CycWidescreen s_widescreen = { apply_widescreen, NULL };

NES_MOD_CONSTRUCTOR(register_widescreen_plugin) {
    if (!cyc_widescreen_register(&s_widescreen))
        fprintf(stderr,
                "[Mods] Failed to register SMB widescreen plugin\n");
}
