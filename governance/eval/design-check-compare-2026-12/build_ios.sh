#!/bin/zsh
# 用法: build_ios.sh <iOS 工作資料夾> <畫面程式資料夾>。每個畫面版本一個工作資料夾。
set -e
here=${0:a:h}; mkdir -p $1; rm -f $1/built.sha $1/App; ln -s $2 $1/App; mkdir -p $1/UITests; cp $here/ios/UITests/CollectTests.swift $1/UITests/
python3.14 $here/ios/gen_proj.py $1
cd $1; lockf -k /tmp/lab58.lock nice xcodebuild build-for-testing -project Lab.xcodeproj -scheme LabUITests -destination 'generic/platform=iOS Simulator' -derivedDataPath build/dd ARCHS=arm64 > build.log 2>&1 || { grep -E 'error:' build.log | head -20; exit 1; }
python3.14 $here/seal.py print App UITests > built.sha
