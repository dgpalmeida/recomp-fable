/* Test session working directory. No polling after warm-up. */
static uint64_t host_now_ns(void);
static int catalog_startup, catalog_area, catalog_active, catalog_flips;
static int catalog_loaded, catalog_failed;
static uint64_t catalog_max_ns;

static void catalog_init(void)
{
    FILE *f = fopen("shader-order.txt", "r");
    unsigned long long key;
    unsigned startup;
    int pos = 0;
    catalog_startup = catalog_area = catalog_flips = 0;
    catalog_loaded = catalog_failed = catalog_active = 0;
    catalog_max_ns = 0;
    if (!f) return;
    while (pos < s_pc_nlist && fscanf(f, "%16llx %u", &key, &startup) == 2) {
        for (int j = pos; j < s_pc_nlist; j++) {
            if (s_pc_list[j] != key) continue;
            s_pc_list[j] = s_pc_list[pos];
            s_pc_list[pos++] = key;
            if (startup && catalog_startup == pos - 1) catalog_startup++;
            break;
        }
    }
    fclose(f);
    catalog_active = pos > 0;
    fprintf(stderr, "  [CATALOG] ordered=%d startup=%d\n", pos, catalog_startup);
}

static int catalog_limit(void)
{
    if (!catalog_active) return NV_GL_PCACHE_WARM;
    if (s_pc_next < catalog_startup) return catalog_startup - s_pc_next;
    if (!catalog_area && (++catalog_flips % 8) == 0) {
        FILE *f = fopen("area.ready", "rb");
        if (f) {
            fclose(f);
            catalog_area = 1;
            fprintf(stderr, "  [CATALOG] area frame=%u remaining=%d\n",
                    s_frame, s_pc_nlist - s_pc_next);
        }
    }
    return catalog_area ? NV_GL_PCACHE_WARM : (catalog_flips % 2 == 0);
}
