# The .rpm carries the files of the .deb. scripts/build-rpm.sh passes their
# directory as payload and the version as deb_version.
Name:           pararena2
Version:        %{deb_version}
Release:        1
Summary:        Score goals on a hoverboard
License:        MIT AND Zlib
URL:            https://github.com/L-K-M/Pararena2
# SDL opens these at run time; every desktop has the ones it needs.
Recommends:     libX11.so.6()(64bit)
Recommends:     libXext.so.6()(64bit)
Recommends:     libXcursor.so.1()(64bit)
Recommends:     libXi.so.6()(64bit)
Recommends:     libXfixes.so.3()(64bit)
Recommends:     libXrandr.so.2()(64bit)
Recommends:     libxkbcommon.so.0()(64bit)
Recommends:     libwayland-client.so.0()(64bit)
Recommends:     libwayland-cursor.so.0()(64bit)
Recommends:     libwayland-egl.so.1()(64bit)
Recommends:     libdecor-0.so.0()(64bit)
Recommends:     libEGL.so.1()(64bit)
Recommends:     libGL.so.1()(64bit)
Recommends:     libudev.so.1()(64bit)
Recommends:     libdbus-1.so.3()(64bit)
Recommends:     libpulse.so.0()(64bit)

%description
John Calhoun's 1992 Macintosh arena game, running its original code on SDL3,
with gamepads, fullscreen and games for up to four players.

%install
mkdir -p %{buildroot}
cp -a %{payload}/. %{buildroot}/

%files
%{_bindir}/pararena2
/usr/lib/pararena2
%{_datadir}/applications/com.softdorothy.pararena2.desktop
%{_datadir}/icons/hicolor/*/apps/com.softdorothy.pararena2.png
%{_datadir}/metainfo/com.softdorothy.pararena2.metainfo.xml
%dir %{_datadir}/doc/pararena2
%license %{_datadir}/doc/pararena2/copyright
%license %{_datadir}/doc/pararena2/SDL3-LICENSE.txt
