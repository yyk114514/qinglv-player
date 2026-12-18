package com.qinglv.player;

import android.graphics.Typeface;

public class Theme {
    public static boolean dark;
    public static int bg;
    public static int onBg;
    public static int surface;
    public static int onSurface;
    public static int surfaceLowest;
    public static int surfaceLow;
    public static int surfaceContainer;
    public static int surfaceContainerHigh;
    public static int surfaceContainerHighest;
    public static int onSurfaceVariant;
    public static int outline;
    public static int outlineVariant;
    public static int primary;
    public static int onPrimary;
    public static int primaryContainer;
    public static int onPrimaryContainer;
    public static int secondaryContainer;
    public static int onSecondaryContainer;
    public static int tertiary;
    public static int tertiaryContainer;
    public static int onTertiaryContainer;
    public static int error;
    public static int errorContainer;
    public static int onErrorContainer;
    public static int scrim;
    public static int ripple;
    public static int rippleStrong;
    public static int cardStroke;
    public static int badgeBg;
    public static int badgeText;
    public static int backdrop;
    public static Typeface fontRegular;
    public static Typeface fontMedium;
    public static Typeface fontBold;

    public static void init(boolean isDark) {
        dark = isDark;
        fontRegular = Typeface.create("sans-serif", Typeface.NORMAL);
        fontMedium = Typeface.create("sans-serif-medium", Typeface.NORMAL);
        fontBold = Typeface.create("sans-serif", Typeface.BOLD);
        if (!isDark) {
            bg = 0xFFFDF7FF;
            onBg = 0xFF1C1B1F;
            surface = 0xFFFDF7FF;
            onSurface = 0xFF1C1B1F;
            surfaceLowest = 0xFFFFFFFF;
            surfaceLow = 0xFFF7F2FA;
            surfaceContainer = 0xFFF1ECF4;
            surfaceContainerHigh = 0xFFEBE6EE;
            surfaceContainerHighest = 0xFFE5E0E8;
            onSurfaceVariant = 0xFF49454F;
            outline = 0xFF79747E;
            outlineVariant = 0xFFCAC4D0;
            primary = 0xFF5B4BDB;
            onPrimary = 0xFFFFFFFF;
            primaryContainer = 0xFFE5DEFF;
            onPrimaryContainer = 0xFF1A0B66;
            secondaryContainer = 0xFFFFD9E3;
            onSecondaryContainer = 0xFF3F0019;
            tertiary = 0xFF006B5A;
            tertiaryContainer = 0xFF9CF2DC;
            onTertiaryContainer = 0xFF00201B;
            error = 0xFFBA1A1A;
            errorContainer = 0xFFFFDAD6;
            onErrorContainer = 0xFF410002;
            scrim = 0xFF000000;
            ripple = 0x1F000000;
            rippleStrong = 0x33FFFFFF;
            cardStroke = 0xFFDCD6E3;
            badgeBg = 0xFFE5DEFF;
            badgeText = 0xFF2B1B8F;
            backdrop = 0xFFE6E3EB;
        } else {
            // Material 3 dark color roles with a deeper, more saturated indigo-violet surface
            bg = 0xFF120C1F;
            onBg = 0xFFEDE7F7;
            surface = 0xFF151022;
            onSurface = 0xFFEDE7F7;
            surfaceLowest = 0xFF0D0917;
            surfaceLow = 0xFF181226;
            surfaceContainer = 0xFF1E1730;
            surfaceContainerHigh = 0xFF271F3D;
            surfaceContainerHighest = 0xFF32284C;
            onSurfaceVariant = 0xFFC9C1DA;
            outline = 0xFF938BA8;
            outlineVariant = 0xFF4A4162;
            primary = 0xFFC8BFFF;
            onPrimary = 0xFF2B1B8F;
            primaryContainer = 0xFF4433C4;
            onPrimaryContainer = 0xFFE5DEFF;
            secondaryContainer = 0xFF5C1136;
            onSecondaryContainer = 0xFFFFD9E3;
            tertiary = 0xFF80D5C1;
            tertiaryContainer = 0xFF005145;
            onTertiaryContainer = 0xFF9CF2DC;
            error = 0xFFFFB4AB;
            errorContainer = 0xFF93000A;
            onErrorContainer = 0xFFFFDAD6;
            scrim = 0xFF000000;
            ripple = 0x33FFFFFF;
            rippleStrong = 0x44FFFFFF;
            cardStroke = 0xFF3D3357;
            badgeBg = 0xFF3B2FA8;
            badgeText = 0xFFE5DEFF;
            backdrop = 0xFF07040D;
        }
    }
}
