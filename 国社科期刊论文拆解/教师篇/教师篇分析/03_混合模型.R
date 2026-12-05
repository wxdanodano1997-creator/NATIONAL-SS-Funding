# 教师篇 步骤D3、D4：RQ3（个体内语义离散）与反应词词频的混合效应模型
# 输入：结果/C_指标_被试x刺激词.csv（由 02_指标与置换检验.py 生成）
# 输出：结果/D3_RQ3_混合模型.csv、结果/D4_词频_混合模型.csv、结果/D3D4_模型信息.txt
# 运行：Rscript 03_混合模型.R
suppressPackageStartupMessages({library(lme4); library(lmerTest); library(emmeans)})
emm_options(lmer.df = "satterthwaite", lmerTest.limit = 1e5)
args <- commandArgs(trailingOnly = FALSE)
here <- dirname(normalizePath(sub("--file=", "", args[grep("--file=", args)])))
outdir <- Sys.getenv("OUT_DIR", file.path(here, "结果"))   # 核查时可改为其他目录
d <- read.csv(file.path(outdir, "C_指标_被试x刺激词.csv"), fileEncoding = "UTF-8-BOM")
d$组别 <- factor(d$组别, levels = c("青年", "中青年", "中年", "老年"))
d$语言 <- factor(d$语言, levels = c("汉语", "英语"))
contrasts(d$语言) <- c(0.5, -0.5)
log <- file(file.path(outdir, "D3D4_模型信息.txt"), open = "wt", encoding = "UTF-8")

# 依次尝试的随机效应结构：最大结构（Barr et al., 2013）→ 去掉相关 → 只留随机截距
fit_seq <- function(fixed, data) {
  re <- c("(1 + 语言 | 被试编号) + (1 + 语言 | 刺激词_英)",
          "(1 + 语言 || 被试编号) + (1 + 语言 || 刺激词_英)",
          "(1 | 被试编号) + (1 | 刺激词_英)")
  for (r in re) {
    m <- lmer(as.formula(paste(fixed, "+", r)), data = data, REML = TRUE,
              control = lmerControl(optimizer = "bobyqa", optCtrl = list(maxfun = 2e5)))
    msgs <- m@optinfo$conv$lme4$messages
    if (is.null(msgs) && !isSingular(m)) return(list(m = m, re = r, note = "收敛，非奇异"))
    cat("  未采用：", r, "；", paste(c(msgs, if (isSingular(m)) "奇异拟合"), collapse = "；"), "\n", file = log)
  }
  list(m = m, re = r, note = "最简结构")
}

# 事先确定的对比（单元格顺序：组别在内层，语言在外层）
lin <- c(-1.5, -0.5, 0.5, 1.5) / 5; old <- c(-1/3, -1/3, -1/3, 1)
K <- list(
  "语言主效应（汉−英，各组平均）"     = c(rep(1/4, 4), rep(-1/4, 4)),
  "年龄线性趋势（两语平均）"           = c(lin, lin) / 2,
  "老年对其余三组（两语平均）"         = c(old, old) / 2,
  "年龄线性趋势 × 语言（汉−英）"       = c(lin, -lin),
  "老年对其余三组 × 语言（汉−英）"     = c(old, -old),
  "汉语内：年龄线性趋势"               = c(lin, rep(0, 4)),
  "汉语内：老年对其余三组"             = c(old, rep(0, 4)),
  "英语内：年龄线性趋势"               = c(rep(0, 4), lin),
  "英语内：老年对其余三组"             = c(rep(0, 4), old))

run <- function(dv, fixed, data, outname, title) {
  data <- data[!is.na(data[[dv]]), ]
  f <- fit_seq(paste(dv, "~", fixed), data)
  e <- emmeans(f$m, ~ 组别 * 语言)
  stopifnot(all(as.character(summary(e)$组别) == rep(levels(d$组别), 2)),
            all(as.character(summary(e)$语言) == rep(levels(d$语言), each = 4)))
  ct <- as.data.frame(summary(contrast(e, K), infer = c(TRUE, TRUE)))
  out <- data.frame(检验 = ct$contrast, 估计值 = ct$estimate, SE = ct$SE, df = ct$df,
                    CI下限 = ct$lower.CL, CI上限 = ct$upper.CL, t = ct$t.ratio, p = ct$p.value)
  em <- as.data.frame(summary(e))
  write.csv(out, file.path(outdir, paste0(outname, ".csv")), row.names = FALSE, fileEncoding = "UTF-8")
  write.csv(em[, c("组别", "语言", "emmean", "SE")], file.path(outdir, paste0(outname, "_估计边际均值.csv")),
            row.names = FALSE, fileEncoding = "UTF-8")
  cat("\n====", title, "====\n固定效应：", dv, "~", fixed, "\n随机效应：", f$re, "（", f$note, "）\n观测数：", nrow(data),
      "；被试", length(unique(data$被试编号)), "；刺激词", length(unique(data$刺激词_英)), "\n", file = log)
  cat(capture.output(print(VarCorr(f$m))), capture.output(print(anova(f$m))), sep = "\n", file = log)
  cat("\n", title, "随机效应：", f$re, "\n"); print(out, digits = 3); print(em, digits = 4)
}

# D3：RQ3，词频（该格所用反应的平均Zipf）在语言内中心化，斜率按语言分别估计
d3 <- d[!is.na(d$个体内语义离散), ]
d3$词频c <- d3$个体内_反应词频 - ave(d3$个体内_反应词频, d3$语言)
run("个体内语义离散", "组别 * 语言 + 语言:词频c", d3, "D3_RQ3_混合模型", "RQ3 个体内语义离散")
# D4：反应词词频
run("反应词词频", "组别 * 语言", d, "D4_词频_混合模型", "反应词词频")
close(log)
