# 教师篇 跨语言一致性（个体层面）步骤3：RQ1（跨语言词汇一致性）与 RQ2（跨语言语义一致性）的混合效应模型与事先确定的对比
# （见《教师篇研究设计_个体层面修订_20261212》第五部分；单位为汉英配对者，被试编号即配对编号）
# 输入：结果/个体_指标_配对x刺激词.csv（由 07_跨语言一致性.py 生成）
# 输出：结果/个体_RQ1_词汇一致性.csv、结果/个体_RQ2_语义一致性.csv（对比与效应量）、对应的 _估计边际均值.csv，
#       结果/个体_补充模型.csv（加入自评英语水平、留学经历后的年龄对比），结果/个体_模型信息.txt
# 运行：LC_ALL=C.UTF-8 Rscript 08_跨语言一致性模型.R
suppressPackageStartupMessages({library(lme4); library(lmerTest); library(emmeans)})
emm_options(lmer.df = "satterthwaite", lmerTest.limit = 1e5)
args <- commandArgs(trailingOnly = FALSE)
here <- dirname(normalizePath(sub("--file=", "", args[grep("--file=", args)])))
outdir <- file.path(here, "结果")
d <- read.csv(file.path(outdir, "个体_指标_配对x刺激词.csv"), fileEncoding = "UTF-8-BOM")
d$组别 <- factor(d$组别, levels = c("青年", "中青年", "中年", "老年"))
d$词性 <- factor(d$词性, levels = c("名词", "动词", "形容词"))
contrasts(d$组别) <- contr.sum(4); contrasts(d$词性) <- contr.sum(3)
# 补充模型的协变量：自评英语水平按 一般、良好、熟练、精通 计 1–4 分并中心化；留学经历 有 = 0.5、无 = −0.5
d$英语水平 <- c(一般 = 1, 良好 = 2, 熟练 = 3, 精通 = 4)[d$自评英语水平]; d$英语水平 <- d$英语水平 - mean(d$英语水平)
d$留学 <- ifelse(d$留学经历 == "是", 0.5, -0.5)   # 效应编码，固定效应截距为总体均值
log <- file(file.path(outdir, "个体_模型信息.txt"), open = "wt", encoding = "UTF-8")

# 依次尝试的随机效应结构：最大结构（Barr et al., 2013）→ 去掉相关 → 只留随机截距
fit_seq <- function(fixed, data) {
  re <- c("(1 + 词性 | 被试编号) + (1 + 组别 | 刺激词_英)",
          "(1 + 词性 || 被试编号) + (1 + 组别 || 刺激词_英)",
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

# 事先确定的对比（单元格顺序：组别在内层，词性在外层：名词、动词、形容词）
lin <- c(-1.5, -0.5, 0.5, 1.5) / 5; old <- c(-1/3, -1/3, -1/3, 1); z4 <- rep(0, 4); q <- rep(1/4, 4)
K <- list(
  "总体均值（指标有效性：是否大于0）"   = rep(1/12, 12),
  "年龄线性趋势（三类词平均）"           = rep(lin, 3) / 3,
  "老年对其余三组（三类词平均）"         = rep(old, 3) / 3,
  "名词−动词（各组平均）"                = c(q, -q, z4),
  "形容词−名词（各组平均，探索性）"      = c(-q, z4, q),
  "形容词−动词（各组平均，探索性）"      = c(z4, -q, q),
  "年龄线性趋势 × 名词−动词"             = c(lin, -lin, z4),
  "老年对其余三组 × 名词−动词"           = c(old, -old, z4))
AGE <- c("年龄线性趋势（三类词平均）", "老年对其余三组（三类词平均）")
POSC <- c("名词−动词（各组平均）", "形容词−名词（各组平均，探索性）", "形容词−动词（各组平均，探索性）")
POSW <- list(c(1, -1, 0), c(-1, 0, 1), c(0, -1, 1))   # 名词、动词、形容词的权重

run <- function(dv, data, outname, title, cov = "") {
  data <- data[!is.na(data[[dv]]), ]
  f <- fit_seq(paste(dv, "~ 组别 * 词性", cov), data)
  e <- emmeans(f$m, ~ 组别 * 词性)
  stopifnot(all(as.character(summary(e)$组别) == rep(levels(d$组别), 3)),
            all(as.character(summary(e)$词性) == rep(levels(d$词性), each = 4)))
  ct <- as.data.frame(summary(contrast(e, K), infer = c(TRUE, TRUE)))
  # 效应量：被试层面均值（各刺激词平均）的组内合并标准差为单位
  pm <- aggregate(data[[dv]], list(被试编号 = data$被试编号, 组别 = data$组别), mean)
  sdp <- sqrt(sum(tapply(pm$x, pm$组别, function(v) sum((v - mean(v))^2))) / (nrow(pm) - 4))
  # 词类对比：刺激词均值（各组平均）的标准差为单位
  cm <- aggregate(data[[dv]], list(刺激词 = data$刺激词_英, 词性 = data$词性), mean)
  sdc <- sd(cm$x)
  out <- data.frame(检验 = ct$contrast, 估计值 = ct$estimate, SE = ct$SE, df = ct$df,
                    CI下限 = ct$lower.CL, CI上限 = ct$upper.CL, t = ct$t.ratio, p = ct$p.value,
                    d = ifelse(ct$contrast %in% AGE, ct$estimate / sdp,
                               ifelse(ct$contrast %in% POSC, ct$estimate / sdc, NA)))
  if (cov != "") {
    cf <- summary(f$m)$coefficients
    cf <- cf[rownames(cf) %in% c("英语水平", "留学"), , drop = FALSE]
    out <- rbind(out, data.frame(检验 = paste0("协变量：", rownames(cf)), 估计值 = cf[, 1], SE = cf[, 2], df = cf[, 3],
                                 CI下限 = NA, CI上限 = NA, t = cf[, 4], p = cf[, 5], d = NA))
  }
  em <- as.data.frame(summary(e))
  write.csv(out, file.path(outdir, paste0(outname, ".csv")), row.names = FALSE, fileEncoding = "UTF-8")
  write.csv(em[, c("组别", "词性", "emmean", "SE")], file.path(outdir, paste0(outname, "_估计边际均值.csv")),
            row.names = FALSE, fileEncoding = "UTF-8")
  cat("\n====", title, "====\n固定效应：", dv, "~ 组别 * 词性", cov, "\n随机效应：", f$re, "（", f$note, "）\n观测数：", nrow(data),
      "；被试", length(unique(data$被试编号)), "；刺激词", length(unique(data$刺激词_英)),
      "\n被试层面均值的组内合并标准差：", sdp, "\n", file = log)
  cat(capture.output(print(VarCorr(f$m))), capture.output(print(anova(f$m))), sep = "\n", file = log)
  cat("\n", title, "随机效应：", f$re, "（", f$note, "）；合并SD =", signif(sdp, 3), "\n"); print(out, digits = 3)
}

run("词汇_指标", d, "个体_RQ1_词汇一致性", "RQ1 跨语言词汇一致性")
run("语义_指标", d, "个体_RQ2_语义一致性", "RQ2 跨语言语义一致性")
# 补充模型：加入自评英语水平与留学经历（设计第五部分第5条）
run("词汇_指标", d, "个体_补充模型_词汇", "补充模型 词汇一致性", "+ 英语水平 + 留学")
run("语义_指标", d, "个体_补充模型_语义", "补充模型 语义一致性", "+ 英语水平 + 留学")
close(log)
