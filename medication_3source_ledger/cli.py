"""
CLI模块 - 出院带药三源一致性Ledger
使用 Click 框架实现命令行接口
"""

import os
import sys
import json
import pickle as pickle_module
import click
from pathlib import Path

from .config_loader import load_config, merge_cli_args
from .data_standardizer import load_prescription_data, load_dispensing_data, load_nursing_data
from .ledger_engine import detect_all_breaks
from .ledger_formatter import format_ledger_cli, format_ledger_html
from .stats_summary import generate_summary, format_summary_text


@click.group()
@click.version_option(version="1.0.0")
def cli():
    """
    出院带药三源一致性Ledger

    关联出院带药处方、药房发药记录、护理执行记录三个数据源，
    枚举「开了方未发药」「发了药未执行」「数量/时间异常」等断裂模式，
    输出Ledger式清单供医保办和医务科核查整改。
    """
    pass


@cli.command()
@click.option(
    "--prescription",
    "-p",
    required=True,
    type=click.Path(exists=True),
    help="处方数据文件路径（CSV或Excel）"
)
@click.option(
    "--dispensing",
    "-d",
    required=True,
    type=click.Path(exists=True),
    help="发药数据文件路径（CSV或Excel）"
)
@click.option(
    "--nursing",
    "-n",
    required=True,
    type=click.Path(exists=True),
    help="护理执行数据文件路径（CSV或Excel）"
)
@click.option(
    "--output",
    "-o",
    type=click.Path(),
    default=None,
    help="输出文件路径（.csv/.json/.html），不指定则输出到终端"
)
@click.option(
    "--config",
    "-c",
    type=click.Path(exists=True),
    default=None,
    help="配置文件路径"
)
@click.option(
    "--time-window",
    "-t",
    type=int,
    default=None,
    help="时间窗口（分钟），覆盖配置文件中的设置"
)
@click.option(
    "--pickle",
    type=click.Path(),
    default=None,
    help="保存断裂记录到pickle文件，供后续 export/stats 命令使用"
)
def analyze(prescription, dispensing, nursing, output, config, time_window, pickle):
    """
    分析三源数据，检测断裂记录

    示例：

        medication-3source-ledger analyze -p prescriptions.csv -d dispensings.csv -n nursings.csv

        medication-3source-ledger analyze -p prescriptions.csv -d dispensings.csv -n nursings.csv -o breaks.csv

        medication-3source-ledger analyze -p prescriptions.csv -d dispensings.csv -n nursings.csv --pickle breaks.pkl
    """
    # 加载配置
    cfg = load_config(config)

    # 时间窗口
    tw = time_window if time_window is not None else cfg.get("time_window_minutes", 30)

    click.echo("=" * 60)
    click.echo("出院带药三源一致性Ledger - 分析")
    click.echo("=" * 60)
    click.echo(f"处方文件: {prescription}")
    click.echo(f"发药文件: {dispensing}")
    click.echo(f"护理执行文件: {nursing}")
    click.echo(f"时间窗口: {tw} 分钟")
    click.echo("")

    # 加载数据
    click.echo("正在加载数据...")
    try:
        prescriptions = load_prescription_data(prescription, cfg)
        click.echo(f"  - 处方记录: {len(prescriptions)} 条")

        dispensings = load_dispensing_data(dispensing, cfg)
        click.echo(f"  - 发药记录: {len(dispensings)} 条")

        nursings = load_nursing_data(nursing, cfg)
        click.echo(f"  - 护理执行记录: {len(nursings)} 条")
    except Exception as e:
        click.echo(f"数据加载失败: {e}", err=True)
        sys.exit(1)

    # 检测断裂
    click.echo("")
    click.echo("正在检测断裂记录...")

    try:
        breaks = detect_all_breaks(prescriptions, dispensings, nursings, tw)
        click.echo(f"  - 检测到 {len(breaks)} 条断裂记录")
    except Exception as e:
        click.echo(f"断裂检测失败: {e}", err=True)
        sys.exit(1)

    # 输出结果
    if output:
        output_path = Path(output)
        ext = output_path.suffix.lower()

        if ext == ".csv":
            # 导出为 CSV
            import pandas as pd
            rows = [b.to_dict() for b in breaks]
            df = pd.DataFrame(rows)
            df.to_csv(output_path, index=False, encoding="utf-8-sig")
            click.echo(f"断裂记录已保存到: {output}")

        elif ext == ".json":
            # 导出为 JSON
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump([b.to_dict() for b in breaks], f, ensure_ascii=False, indent=2)
            click.echo(f"断裂记录已保存到: {output}")

        elif ext == ".html":
            # 导出为 HTML
            html_content = format_ledger_html(breaks)
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(html_content)
            click.echo(f"断裂记录已保存到: {output}")

        else:
            click.echo(f"不支持的输出格式: {ext}，请使用 .csv、.json 或 .html", err=True)
            sys.exit(1)
    else:
        # 输出到终端
        click.echo("")
        click.echo(format_ledger_cli(breaks))

    # 保存 pickle 文件
    if pickle:
        with open(pickle, "wb") as f:
            pickle_module.dump(breaks, f)
        click.echo(f"断裂记录已保存到 pickle 文件: {pickle}")

    # 打印统计摘要
    click.echo("")
    click.echo(format_summary_text(breaks))


@cli.command()
@click.option(
    "--pickle",
    "-p",
    required=True,
    type=click.Path(exists=True),
    help="断裂记录 pickle 文件路径"
)
@click.option(
    "--format",
    "-f",
    type=click.Choice(["csv", "json", "html"]),
    default="csv",
    help="导出格式"
)
@click.option(
    "--output",
    "-o",
    type=click.Path(),
    default=None,
    help="输出文件路径"
)
def export(pickle, format, output):
    """
    导出断裂记录到指定格式

    示例：

        medication-3source-ledger export -p breaks.pkl -f csv -o breaks.csv

        medication-3source-ledger export -p breaks.pkl -f json -o breaks.json

        medication-3source-ledger export -p breaks.pkl -f html -o breaks.html
    """
    # 加载 pickle 文件
    try:
        with open(pickle, "rb") as f:
            breaks = pickle_module.load(f)
        click.echo(f"已加载 {len(breaks)} 条断裂记录")
    except Exception as e:
        click.echo(f"加载 pickle 文件失败: {e}", err=True)
        sys.exit(1)

    # 确定输出目标
    if output is None:
        # 输出到终端或标准输出
        if format == "csv":
            import pandas as pd
            rows = [b.to_dict() for b in breaks]
            df = pd.DataFrame(rows)
            click.echo(df.to_csv(index=False))
        elif format == "json":
            click.echo(json.dumps([b.to_dict() for b in breaks], ensure_ascii=False, indent=2))
        elif format == "html":
            click.echo(format_ledger_html(breaks))
    else:
        output_path = Path(output)

        if format == "csv":
            import pandas as pd
            rows = [b.to_dict() for b in breaks]
            df = pd.DataFrame(rows)
            df.to_csv(output_path, index=False, encoding="utf-8-sig")
            click.echo(f"已导出到: {output}")

        elif format == "json":
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump([b.to_dict() for b in breaks], f, ensure_ascii=False, indent=2)
            click.echo(f"已导出到: {output}")

        elif format == "html":
            html_content = format_ledger_html(breaks)
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(html_content)
            click.echo(f"已导出到: {output}")


@cli.command()
@click.option(
    "--pickle",
    "-p",
    required=True,
    type=click.Path(exists=True),
    help="断裂记录 pickle 文件路径"
)
@click.option(
    "--format",
    "-f",
    type=click.Choice(["text", "json"]),
    default="text",
    help="输出格式"
)
def stats(pickle, format):
    """
    输出统计摘要

    示例：

        medication-3source-ledger stats -p breaks.pkl

        medication-3source-ledger stats -p breaks.pkl -f json
    """
    # 加载 pickle 文件
    try:
        with open(pickle, "rb") as f:
            breaks = pickle_module.load(f)
        click.echo(f"已加载 {len(breaks)} 条断裂记录")
    except Exception as e:
        click.echo(f"加载 pickle 文件失败: {e}", err=True)
        sys.exit(1)

    # 生成统计摘要
    if format == "text":
        click.echo("")
        click.echo(format_summary_text(breaks))
    elif format == "json":
        summary = generate_summary(breaks)
        click.echo(json.dumps(summary, ensure_ascii=False, indent=2))


@cli.command()
@click.option(
    "--host",
    type=str,
    default="127.0.0.1",
    help="Web 服务监听地址"
)
@click.option(
    "--port",
    type=int,
    default=5000,
    help="Web 服务监听端口"
)
@click.option(
    "--debug",
    is_flag=True,
    help="启用调试模式"
)
def serve(host, port, debug):
    """
    启动 Web 服务

    示例：

        medication-3source-ledger serve

        medication-3source-ledger serve --host 0.0.0.0 --port 8080

        medication-3source-ledger serve --debug
    """
    try:
        from .web import app
    except ImportError:
        click.echo("错误: Web 模块尚未实现（task 14）", err=True)
        click.echo("请先完成任务 14: 创建Web服务模块", err=True)
        sys.exit(1)

    click.echo(f"启动 Web 服务...")
    click.echo(f"  地址: http://{host}:{port}")
    click.echo(f"  调试: {debug}")
    click.echo("")
    click.echo("按 Ctrl+C 停止服务")

    try:
        app.run(host=host, port=port, debug=debug)
    except Exception as e:
        click.echo(f"Web 服务启动失败: {e}", err=True)
        sys.exit(1)


def main():
    """CLI 入口函数"""
    cli()


if __name__ == "__main__":
    main()