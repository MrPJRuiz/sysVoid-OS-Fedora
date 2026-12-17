Name:           sysvoid-branding
Version:        1.0
Release:        4
Summary:        Keep the sysVoid OS visual identity across Fedora KDE updates
License:        GPL-3.0-or-later
BuildArch:      noarch
Source0:        refresh.py
Source1:        15-sysvoid.install
Source2:        setup-characters.png
Requires:       /usr/bin/python3
Requires:       /usr/sbin/restorecon

%description
Reapply the sysVoid image's branding to Fedora-owned defaults after RPM
transactions and before new boot entries and initramfs images are created.

%install
install -Dm755 %{SOURCE0} %{buildroot}/usr/libexec/sysvoid-branding
install -Dm755 %{SOURCE1} %{buildroot}/usr/lib/kernel/install.d/15-sysvoid.install
install -Dm644 %{SOURCE2} %{buildroot}/usr/share/sysvoid/setup-characters.png

%files
/usr/libexec/sysvoid-branding
/usr/lib/kernel/install.d/15-sysvoid.install
/usr/share/sysvoid/setup-characters.png

%posttrans
/usr/libexec/sysvoid-branding

# RPM indexes directory prefixes, not single filenames. The two Fedora
# release packages also install their edition tags under swidtag.
%transfiletriggerin -- /etc /usr/lib/swidtag/fedoraproject.org /usr/share/plymouth/themes/spinner /usr/share/plymouth/themes/bgrt /usr/share/plasma-setup /usr/share/plasma/packages/org.kde.plasmasetup.prepare /usr/share/plasma/packages/org.kde.plasmasetup.finished /usr/lib/plasmalogin /usr/share/kde-settings/kde-profile/default/xdg /usr/share/plasma/plasma-welcome
if grep -E '^(/etc/(os-release|default/grub|xdg/kcm-about-distrorc|plasmalogin.conf)$|/usr/)' >/dev/null; then
    /usr/libexec/sysvoid-branding
fi
