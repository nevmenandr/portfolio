library(gutenbergr)
library(tidyverse)

# 1. Загрузка корпусов
# Tulips and Chimneys (1923) — выбор локальной папки с текстами из архива cummings.ee
picked_file <- file.choose()
tulips_files <- list.files(dirname(picked_file), pattern = "\\.txt$", recursive = TRUE, full.names = TRUE)

tulips <- tibble(
  text = unlist(map(tulips_files, read_lines)),
  book = "Tulips & Chimneys (1923)"
)

# Is 5 (1926) — из библиотеки Project Gutenberg (ID 77021)
is5 <- gutenberg_download(77021) |>
  mutate(book = "Is 5 (1926)")

corpus <- bind_rows(tulips, is5)

# 2. Токенизация и расчёт относительной частотности (на 10 000 слов)
word_freqs <- corpus |>
  mutate(word = str_extract_all(str_to_lower(text), "[a-z]+")) |>
  unnest(word) |>
  count(book, word, name = "n") |>
  group_by(book) |>
  mutate(
    total_words = sum(n),
    rel_freq = (n / total_words) * 10000
  ) |>
  ungroup()

# 3. Лемматизация и отбор 8 ключевых маркеров
target_words <- c(
  "flower", "little", "soul", "spring",
  "sweet", "dream", "green", "child"
)

plot_data <- word_freqs |>
  mutate(
    word = case_when(
      word %in% c("flower", "flowers")                       ~ "flower",
      word %in% c("child", "children")                       ~ "child",
      word %in% c("soul", "souls")                           ~ "soul",
      word %in% c("spring", "springs")                       ~ "spring",
      word %in% c("dream", "dreams", "dreamed", "dreaming")  ~ "dream",
      word %in% c("sweet", "sweeter", "sweetest", "sweetly") ~ "sweet",
      word %in% c("green", "greens", "greener")              ~ "green",
      TRUE                                                   ~ word
    )
  ) |>
  filter(word %in% target_words) |>
  group_by(book, word) |>
  summarise(n = sum(n), rel_freq = sum(rel_freq), .groups = "drop") |>
  mutate(book = factor(book, levels = c("Is 5 (1926)", "Tulips & Chimneys (1923)")))

# 4. Построение и сохранение графика
ggplot(plot_data, aes(x = reorder(word, rel_freq), y = rel_freq, fill = book)) +
  geom_col(position = position_dodge(width = 0.8), width = 0.75) +
  geom_text(
    aes(label = round(rel_freq, 1)),
    position = position_dodge(width = 0.8),
    hjust = -0.15,
    size = 3.5,
    color = "gray25"
  ) +
  scale_fill_manual(
    values = c(
      "Tulips & Chimneys (1923)" = "#6D597A",
      "Is 5 (1926)"              = "#E56B6F" 
    ),
    guide = guide_legend(reverse = TRUE)
  ) +
  scale_y_continuous(expand = expansion(mult = c(0, 0.15))) +
  coord_flip() +
  labs(
    title = "Конструирование невинности в поэзии Э. Э. Каммингса",
    subtitle = "Относительная частотность маркеров (на 10 000 слов)",
    x = NULL,
    y = "Частотность на 10 000 слов",
    fill = "Сборник"
  ) +
  theme_minimal(base_size = 13) +
  theme(legend.position = "top", panel.grid.major.y = element_blank())

ggsave("cummings_innocence_final.png", width = 8.5, height = 5.2, dpi = 300)
