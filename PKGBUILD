# Maintainer: seratg <seratg@users.noreply.github.com>
pkgname=mango-settings-git
_name=mango-settings
pkgver=r1.0000000
pkgrel=1
pkgdesc="Settings app for the Mango Wayland compositor"
arch=(any)
url="https://github.com/seratg/mango-settings"
license=(GPL-3.0-or-later)
depends=(mangowm python python-gobject gtk4 libadwaita hicolor-icon-theme)
makedepends=(git)
provides=($_name)
conflicts=($_name)
source=("git+$url.git")
sha256sums=(SKIP)

pkgver() {
    cd $_name
    printf 'r%s.%s' "$(git rev-list --count HEAD)" "$(git rev-parse --short=7 HEAD)"
}

check() {
    make -C $_name test
}

package() {
    make -C $_name DESTDIR="$pkgdir" PREFIX=/usr install
}
