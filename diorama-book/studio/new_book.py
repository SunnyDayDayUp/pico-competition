"""Create an independent, unapproved story with no inherited art or assets."""
import argparse
from server import IDENT, STORIES, write, normalize


def create(slug, title):
    if not IDENT.fullmatch(slug) or not title.strip():
        raise ValueError('请填写书名，目录名用小写字母、数字、下划线或短横线，首位为字母或数字。')
    book = dict(title=title.strip(), edition='初稿', source='', style='', checked=[],
                pages=[dict(id='opening', title='开篇', seconds=30, text='', voice='',
                            scene='', sound='', panorama='', note='')], approved=False, assets={})
    normalize(book)
    folder = STORIES / slug
    folder.mkdir(exist_ok=False)
    write(folder, book)
    return folder


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('slug')
    parser.add_argument('title')
    args = parser.parse_args()
    try:
        print(create(args.slug, args.title))
    except (FileExistsError, ValueError) as err:
        parser.error(str(err))
