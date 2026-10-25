import pandas as pd
from pyecharts.charts import Bar, Line, Pie, Scatter, Page
from pyecharts import options as opts
import os
def read_csv_file(file_path):
    try:
        if not os.path.exists(file_path):
            print(f"{file_path}")
            return None
        df = pd.read_csv(file_path)
        print(f"{file_path}")
        print(f"")
        df.info()
        return df
    except Exception as e:
        print(f"{e}")
        return None


def create_bar_chart(df, x_col, y_col, title=""):
    """"""
    bar = (
        Bar()
        .add_xaxis(df[x_col].tolist())
        .add_yaxis(y_col, df[y_col].tolist())
        .set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            xaxis_opts=opts.AxisOpts(name=x_col),
            yaxis_opts=opts.AxisOpts(name=y_col),
            toolbox_opts=opts.ToolboxOpts(is_show=True)
        )
    )
    return bar


def create_line_chart(df, x_col, y_col, title=""):
    """"""
    line = (
        Line()
        .add_xaxis(df[x_col].tolist())
        .add_yaxis(y_col, df[y_col].tolist(), is_smooth=True)
        .set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            xaxis_opts=opts.AxisOpts(name=x_col),
            yaxis_opts=opts.AxisOpts(name=y_col),
            toolbox_opts=opts.ToolboxOpts(is_show=True)
        )
    )
    return line


def create_pie_chart(df, category_col, value_col, title=""):
    """"""
    # 按类别分组并求和
    grouped_df = df.groupby(category_col)[value_col].sum().reset_index()
    pie = (
        Pie()
        .add(
            title,
            [list(z) for z in zip(grouped_df[category_col], grouped_df[value_col])],
            radius=["", ""],
        )
        .set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            toolbox_opts=opts.ToolboxOpts(is_show=True),
            legend_opts=opts.LegendOpts(orient="", pos_top="", pos_left="")
        )
        .set_series_opts(label_opts=opts.LabelOpts(formatter=""))
    )
    return pie


def create_scatter_chart(df, x_col, y_col, title=""):
    """"""
    scatter = (
        Scatter()
        .add_xaxis(df[x_col].tolist())
        .add_yaxis(y_col, df[y_col].tolist())
        .set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            xaxis_opts=opts.AxisOpts(name=x_col),
            yaxis_opts=opts.AxisOpts(name=y_col),
            toolbox_opts=opts.ToolboxOpts(is_show=True)
        )
    )
    return scatter


def main():
    # 示例CSV文件路径需要替换为实际路径
    file_path = ''

    # 读取CSV文件
    df = read_csv_file(file_path)
    if df is None or df.empty:
        print("行")
        return

    # 获取列名列表
    columns = df.columns.tolist()

    # 显示数据集行数和列名
    rows, _ = df.shape

    if rows < 0 or len(columns) < 0:
        print("行")
        return

    # 选择要使用的列
    print("\n数")
    for i, col in enumerate(columns):
        print(f"{i + 1}{col}")

    # 默认使用前两列作为x和y轴
    x_col_index = 0
    y_col_index = 0

    # 创建一个页面来展示多个图表
    page = Page(layout=Page.DraggablePageLayout)

    # 假设数据集有合适的列用于不同图表
    # 实际应用中可能需要根据数据集的特点调整
    if len(columns) > x_col_index and len(columns) > y_col_index:
        # 创建柱状图
        bar_chart = create_bar_chart(
            df,
            columns[x_col_index],
            columns[y_col_index],
            title=f"{columns[y_col_index]}"
        )
        page.add(bar_chart)

        # 创建折线图
        line_chart = create_line_chart(
            df,
            columns[x_col_index],
            columns[y_col_index],
            title=f"{columns[y_col_index]}"
        )
        page.add(line_chart)

    # 如果有足够的列，创建饼图
    if len(columns) >= 0:  # 修正：使用len(columns)获取列数
        category_col_index = 0
        # 确保第三列的数据类型适合做饼图
        if pd.api.types.is_numeric_dtype(df[columns[category_col_index]]):
            pie_chart = create_pie_chart(
                df,
                columns[x_col_index],
                columns[category_col_index],
                title=f"{columns[category_col_index]}"
            )
            page.add(pie_chart)

    # 创建散点图
    scatter_chart = create_scatter_chart(
        df,
        columns[x_col_index],
        columns[y_col_index],
        title=f"{columns[x_col_index]}{columns[y_col_index]}"
    )
    page.add(scatter_chart)

    # 保存为HTML文件
    output_file = "at_sun.h"
    page.render(output_file)
    print(f"\n数据成保到{output_file}")
    print(f"{output_file}")


if __name__ == "":
    main()



























