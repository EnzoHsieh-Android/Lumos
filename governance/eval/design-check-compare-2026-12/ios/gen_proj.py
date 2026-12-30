"""產生最小的 Xcode 專案(不用任何專案產生工具)。"""

import os
import sys

here = sys.argv[1]
common = 'SDKROOT = iphoneos; IPHONEOS_DEPLOYMENT_TARGET = 26.0; SWIFT_VERSION = 5.0; GENERATE_INFOPLIST_FILE = YES; CODE_SIGNING_ALLOWED = NO; TARGETED_DEVICE_FAMILY = 1; PRODUCT_NAME = "$(TARGET_NAME)"; ONLY_ACTIVE_ARCH = YES; ALWAYS_SEARCH_USER_PATHS = NO;'
os.makedirs(here + "/Lab.xcodeproj", exist_ok=True)
open(here + "/Lab.xcodeproj/project.pbxproj", "w").write(
    """// !$*UTF8*$!
{ archiveVersion = 1; classes = {}; objectVersion = 77; objects = {
A01 = {isa = PBXProject; buildConfigurationList = C01; compatibilityVersion = "Xcode 16.0"; mainGroup = G01; productRefGroup = G02; targets = (T01, T02); };
G01 = {isa = PBXGroup; children = (S01, S02, G02); sourceTree = "<group>"; };
G02 = {isa = PBXGroup; children = (P01, P02); name = Products; sourceTree = "<group>"; };
S01 = {isa = PBXFileSystemSynchronizedRootGroup; path = App; sourceTree = "<group>"; };
S02 = {isa = PBXFileSystemSynchronizedRootGroup; path = UITests; sourceTree = "<group>"; };
P01 = {isa = PBXFileReference; explicitFileType = wrapper.application; path = Lab.app; sourceTree = BUILT_PRODUCTS_DIR; };
P02 = {isa = PBXFileReference; explicitFileType = wrapper.cfbundle; path = LabUITests.xctest; sourceTree = BUILT_PRODUCTS_DIR; };
B11 = {isa = PBXSourcesBuildPhase; files = (); }; B12 = {isa = PBXFrameworksBuildPhase; files = (); }; B13 = {isa = PBXResourcesBuildPhase; files = (); };
B21 = {isa = PBXSourcesBuildPhase; files = (); }; B22 = {isa = PBXFrameworksBuildPhase; files = (); }; B23 = {isa = PBXResourcesBuildPhase; files = (); };
T01 = {isa = PBXNativeTarget; name = Lab; productName = Lab; productReference = P01; productType = "com.apple.product-type.application"; buildPhases = (B11, B12, B13); buildRules = (); dependencies = (); fileSystemSynchronizedGroups = (S01); buildConfigurationList = C11; };
T02 = {isa = PBXNativeTarget; name = LabUITests; productName = LabUITests; productReference = P02; productType = "com.apple.product-type.bundle.ui-testing"; buildPhases = (B21, B22, B23); buildRules = (); dependencies = (D01); fileSystemSynchronizedGroups = (S02); buildConfigurationList = C21; };
D01 = {isa = PBXTargetDependency; target = T01; targetProxy = X01; };
X01 = {isa = PBXContainerItemProxy; containerPortal = A01; proxyType = 1; remoteGlobalIDString = T01; remoteInfo = Lab; };
C01 = {isa = XCConfigurationList; buildConfigurations = (K01); defaultConfigurationName = Debug; };
C11 = {isa = XCConfigurationList; buildConfigurations = (K11); defaultConfigurationName = Debug; };
C21 = {isa = XCConfigurationList; buildConfigurations = (K21); defaultConfigurationName = Debug; };
K01 = {isa = XCBuildConfiguration; name = Debug; buildSettings = { %s }; };
K11 = {isa = XCBuildConfiguration; name = Debug; buildSettings = { PRODUCT_BUNDLE_IDENTIFIER = com.example.lab58; INFOPLIST_KEY_UILaunchScreen_Generation = YES; INFOPLIST_KEY_UIApplicationSceneManifest_Generation = YES; }; };
K21 = {isa = XCBuildConfiguration; name = Debug; buildSettings = { PRODUCT_BUNDLE_IDENTIFIER = com.example.lab58.uitests; TEST_TARGET_NAME = Lab; }; };
}; rootObject = A01; }
"""
    % common
)
